"""Add only /play to the old origin; validate and gracefully reload, preserving its root site."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time
import urllib.request

assert os.geteuid() == 0 and os.uname().nodename == 'alpha'
root = Path('/opt/ascend-public')
baseline = Path((root / 'baseline-path').read_text().strip())
config = Path('/home/admim/Ascend/deploy/nginx.conf')
before = config.read_bytes()
marker = b'  location = /healthz'
assert before.count(marker) == 1
block = b'''  # ASCEND-PLAY-BEGIN: additive route, keep the root site unchanged.
  location = /play { return 308 /play/; }
  location ^~ /play/ {
    client_max_body_size 3m;
    resolver 127.0.0.11 valid=10s ipv6=off;
    set $ascend_play_site http://ascend-public-site;
    proxy_pass $ascend_play_site$request_uri;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header CF-Connecting-IP $remote_addr;
    proxy_read_timeout 75s;
    proxy_connect_timeout 5s;
    proxy_buffering off;
    # Override inherited legacy headers; the new origin supplies its own full policy.
    add_header X-Ascend-Path play always;
  }
  # ASCEND-PLAY-END

'''
assert b'ASCEND-PLAY-BEGIN' not in before, 'Route already installed; inspect rather than appending duplicates'
subprocess.run(['docker', 'exec', 'ascend-public-web-1', 'nginx', '-t'], check=True)
network = subprocess.check_output(['docker', 'inspect', '--format', '{{json .NetworkSettings.Networks}}', 'player-system-web-1'])
if 'ascend-public-edge' not in json.loads(network):
    subprocess.run(['docker', 'network', 'connect', 'ascend-public-edge', 'player-system-web-1'], check=True)
old_html = urllib.request.urlopen('http://127.0.0.1:8083/', timeout=10).read()
(baseline / 'existing-nginx-original.conf').write_bytes(before)
try:
    # Preserve the inode: the existing container has a single-file bind mount.
    with config.open('wb') as handle:
        handle.write(before.replace(marker, block + marker, 1))
    subprocess.run(['docker', 'exec', 'player-system-web-1', 'nginx', '-t'], check=True)
    subprocess.run(['docker', 'exec', 'player-system-web-1', 'nginx', '-s', 'reload'], check=True)
    # A graceful reload can briefly finish requests on the previous worker config.
    for attempt in range(20):
        response = urllib.request.urlopen('http://127.0.0.1:8083/play/api/v1/ready', timeout=15)
        if response.headers.get('X-Ascend-Release') == 'ascend-public-20261116':
            assert json.load(response)['status'] == 'ready'
            break
        response.close()
        time.sleep(0.25)
    else:
        raise RuntimeError('New route was not activated after graceful reload')
    assert urllib.request.urlopen('http://127.0.0.1:8083/', timeout=10).read() == old_html
    assert json.load(urllib.request.urlopen('http://127.0.0.1:8083/api/v1/ready', timeout=10))['status'] == 'ready'
except Exception:
    config.write_bytes(before)
    subprocess.run(['docker', 'exec', 'player-system-web-1', 'nginx', '-s', 'reload'], check=True)
    raise
result = {'status': 'path_installed', 'path': '/play/', 'cloudflare_changed': False, 'existing_root_html_unchanged': True,
          'root_html_sha256': hashlib.sha256(old_html).hexdigest(), 'old_origin_ready': True, 'new_origin_ready': True}
(root / 'path-route-result.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result))
