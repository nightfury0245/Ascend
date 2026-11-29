"""Synthetic new-public-stack smoke test, run as root on Alpha; deletes only its own player."""
import base64
import http.cookiejar
import json
from pathlib import Path
import secrets
import ssl
import time
import urllib.error
import urllib.request

context = ssl.create_default_context()
jar = http.cookiejar.CookieJar()
client = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context),
                                   urllib.request.HTTPCookieProcessor(jar))
report = {'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'checks': []}
token = None
password = secrets.token_urlsafe(30)


def request(method, path, body=None, expected=200, origin=False, extra=None):
    url = 'https://ascend.tdklab.online/play/api/v1' + path
    headers = {'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0 AscendDeploymentCheck/1.0'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    headers.update(extra or {})
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers=headers, method=method)
    try:
        response = client.open(req, timeout=45)
    except urllib.error.HTTPError as error:
        if error.code == expected:
            return None, error.headers
        raise RuntimeError(f'{method} {path} returned HTTP{error.code}') from None
    if response.status != expected:
        raise RuntimeError(f'{method} {path} returned HTTP{response.status}')
    data = response.read()
    return json.loads(data) if data else None, response.headers


try:
    status, headers = request('GET', '/auth/status', origin=True)
    assert headers.get('X-Ascend-Release') == 'ascend-public-20261116', 'Wrong origin release'
    assert status['setup_required'] and status['registration_open'], 'New public DB must be empty before this test'
    setup, _ = request('POST', '/auth/setup', {'email': 'deployment-' + secrets.token_hex(5) + '@example.com',
                       'password': password, 'display_name': 'Synthetic deployment smoke', 'timezone': 'Asia/Kolkata'}, 201)
    token = setup['access_token']
    cookies = {cookie.name: cookie for cookie in jar}
    assert cookies['ascend_play_refresh'].secure and cookies['ascend_play_csrf'].secure, 'Cookies must be Secure'
    assert cookies['ascend_play_refresh'].path == '/play/api/v1/auth'
    assert cookies['ascend_play_csrf'].path == '/play/'
    assert not any(cookie.domain_specified for cookie in cookies.values()), 'Cookies must be host-only'
    report['checks'].append('signup_secure_host_only_cookies')
    request('POST', '/auth/refresh', {}, expected=403)
    renewed, _ = request('POST', '/auth/refresh', {}, extra={
        'X-CSRF-Token': cookies['ascend_play_csrf'].value,
        'Cookie': 'ps_refresh=synthetic-root; ps_csrf=synthetic-root; ascend_play_refresh=' + cookies['ascend_play_refresh'].value
                  + '; ascend_play_csrf=' + cookies['ascend_play_csrf'].value})
    token = renewed['access_token']
    report['checks'].append('csrf_and_refresh_rotation')
    me, _ = request('GET', '/me', origin=True)
    assert me['id'] == setup['player']['id'], 'Origin must use the new backend'
    onboarding = {'display_name': 'Synthetic deployment smoke', 'timezone': 'Asia/Kolkata',
                  'north_star': {'statement': 'Practise useful Python skills', 'values': ['Learning']},
                  'priorities': {'money': 'maintain', 'career': 'focus', 'relationships': 'maintain',
                                 'workout': 'maintain', 'health': 'maintain'},
                  'capacity': {'weekday_minutes': 30, 'weekend_minutes': 45, 'wake_time': '07:00',
                               'sleep_time': '23:00', 'preferred_window': 'evening'}}
    request('POST', '/onboarding/complete', onboarding, expected=201, origin=True)
    request('GET', '/status', origin=True)
    report['checks'].append('origin_onboarding_and_home')
    raw = b'Synthetic CV: Python, SQL, APIs.\n' + b' ' * 1_100_000
    cv, _ = request('POST', '/scans/career/cv', {'filename': 'synthetic-smoke.txt',
                    'content_base64': base64.b64encode(raw).decode()}, origin=True)
    assert cv['cv']['filename'] == 'synthetic-smoke.txt', 'CV upload missing'
    report['checks'].append('cv_upload_over_1mb_through_both_proxies')
    challenge, _ = request('POST', '/practice/sessions', {'topic_key': 'python', 'mode': 'ai'}, origin=True)
    assert len(challenge['questions']) == 5 and challenge['xp_awarded'] == 0, 'Challenge/reward baseline invalid'
    report['practice_source'] = challenge['source']
    assert challenge['source'] == 'strata_selected', 'Real model selection did not succeed'
    report['checks'].append('origin_to_ole_to_strata_five_questions_no_unearned_xp')
    speech, _ = request('GET', '/internet-calls/health', origin=True)
    assert speech['ready'], 'Speech worker unavailable'
    report['checks'].append('private_speech_worker_readiness')
    report['status'] = 'passed'
except Exception as error:
    report.update(status='failed', failure=type(error).__name__ + ': ' + str(error))
finally:
    if token:
        try:
            request('DELETE', '/me', {'password': password}, expected=204, origin=True)
            report['synthetic_player_deleted'] = True
        except Exception:
            report['synthetic_player_deleted'] = False
    result, _ = request('GET', '/auth/status', origin=True)
    report['empty_after_cleanup'] = result['setup_required']
    Path('/opt/ascend-public/smoke-origin.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))
if report.get('status') != 'passed' or not report.get('synthetic_player_deleted'):
    raise SystemExit(1)
