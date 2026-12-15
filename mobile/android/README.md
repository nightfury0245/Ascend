# Ascend Android development install

**Current:**0.2.2-voice-playback/code4, [native fixes/demo evidence](../../docs/implementation/PHONE_VOICE_TEST_2026-11-15.md). Permissions: INTERNET, RECORD_AUDIO and normal MODIFY_AUDIO_SETTINGS. Owned-origin-only audio capture and delayed call playback; no new native bridge/debugging/contacts/SMS/telephone access. APK SHA256 `AD515BBBC2B4CC6BBCCF67AAF8CAD3C15661BD69A2742E80C1144EE48776C367`. Updated both phones without clearing data. Redmi demo signed in; clean-phrase ASR and Pixel's own audio flow remain unverified. Older version/permission records below are historical.

**Later same-day app update:** [signup/phone release](../../docs/implementation/SIGNUP_PHONE_RETEST_2026-11-14.md) deployed to OLE main (schema 0009). No APK change needed: served app now offers signup/sign-in and Player → Phone & calling. Operator account reset after backup at their request, ready for signup with their own password. Both shells relaunched; Redmi fresh signup visually verified; Pixel currently locked, so the refreshed page was not visually verified there. Historical initial-install results below remain distinct.

**ID:** `MOBILE-DEV-001` · **Installed:** 2026-11-14 · **Package:** `online.tdklab.ascend.dev` · **Version:** `0.1.0-ole` (code 1).

This small native WebView shell opens the existing **OLE main app**, not either A/B demo or frozen Alpha production. It installs as **Ascend** with a launcher icon on both authorized phones. Server-side app updates appear without rebuilding the APK; shell changes require rebuilding/reinstalling. The frontend is not bundled for offline use.

## Installed and observed

| Device | Operator role | Observed Android API | Result |
| --- | --- | --- | --- |
| Redmi K50i (`192.168.1.3`, model 22041216I) | Visual testing | 34 | Paired, installed, launched; sign-in screen visually verified; disconnect/retry recovery passed |
| Pixel 6a (`192.168.1.10`) | Personal phone | 37 | Existing pairing connected, installed, launched; sign-in screen visually verified |

Both use the same main OLE backend/database. No account was created, signed in, reset, or impersonated. This is not a Play Store release or a completed native mobile product. Post-login flows, CV file selection/upload, session persistence after real sign-in and long-running background behavior are **not yet verified on these devices**.

## Connection and reconnection

The private development route is:

```text
Phone WebView http://127.0.0.1:18080
  -> authenticated wireless ADB reverse
  -> desktop loopback :18080
  -> pinned-key SSH forwarding
  -> OLE loopback :8080 -> existing web/API/PostgreSQL
```

The desktop and OLE must be running, the desktop standby supervisor must have restored its SSH tunnel, and wireless debugging must remain connected. Phone Wi-Fi/ADB disconnection or desktop reboot can drop the phone reverse mapping. Since 2026-12-15 `phone_link.py` (run by the desktop standby supervisor) reconnects and restores the forwarding automatically; see below. This is not yet usable independently over mobile data/away from this setup.

From desktop PowerShell, with the paired phones unlocked and wireless debugging enabled on the same Wi-Fi:

```powershell
& 'E:\Gigs\Couch\Ascend\mobile\android\connect.ps1'
# Only the personal Pixel:
& 'E:\Gigs\Couch\Ascend\mobile\android\connect.ps1' -DeviceAddress '192.168.1.10'
```

The script discovers each authorized phone's current TLS connection port with `adb mdns services`, connects, restores only `tcp:18080` and launches Ascend. It does not pair unknown devices, change phone settings, or clear app data. A changed IP must be explicitly reviewed/updated. Pairing codes expire and are not saved here; use the phone's current pairing dialog when re-pairing is actually required.

## Rebuild and update

Installed prerequisites: Android SDK platform 35/build-tools 35.0.0 and Microsoft OpenJDK 21.0.8. No Gradle/Node/remote dependency download is needed. Build-tool/JDK paths can be passed explicitly to `build.ps1`.

```powershell
& 'E:\Gigs\Couch\Ascend\mobile\android\check.ps1'
& 'E:\Gigs\Couch\Ascend\mobile\android\build.ps1'
& 'E:\Gigs\Couch\Ascend\mobile\android\connect.ps1' -Install
```

APK: `E:\Gigs\Couch\Ascend\output\android\ascend-ole-debug.apk` (16,940 bytes for initial build).

Initial installed SHA256: `9C54F9FB8C4F63A88C6FDB24988774DEC135EC52B2E617A86744392824EB2DA4`.

The build verifies APK signatures with Google's `apksigner` (v2/v3 passed). The retained local debug keystore under ignored `output/android/` permits `adb install -r` updates without deleting the app's local session. It is a development identity, not a production signing key. Do not delete it then silently uninstall a signature-mismatched installed app. All APKs/build output/screenshots are Git-ignored. Java compilation emits source-8/deprecation warnings; compilation, DEX conversion, alignment and signature verification succeeded.

## Scope and boundaries

- Manifest requests only `INTERNET`. Android 37 on the Pixel also displayed a system-generated compatibility `ACCESS_LOCAL_NETWORK` grant; it was not explicitly requested by this manifest. No runtime permission prompts were accepted or phone privacy settings changed during installation.
- No contacts, SMS, phone-call, camera, microphone, health, media-library or broad storage permissions. Installing the shell does not enable calling consent or live dialing.
- HTTP is restricted by Android network configuration to loopback `127.0.0.1`; no cleartext LAN backend or public Strata endpoint was opened. ADB uses paired TLS, and the existing SSH hop uses the pinned host/key.
- WebView navigation and resource requests are restricted to the exact loopback app origin; user-activated HTTPS links open in the browser. No JavaScript-to-native bridge, WebView remote debugging, arbitrary intent navigation, file/content URL browsing or third-party cookies. Android Safe Browsing remains enabled.
- The system document picker is invoked only by the existing CV upload control, for a user-selected PDF/DOCX/TXT/MD file. Cancellation cancels the callback; no document is automatically picked, enumerated or uploaded. End-to-end upload is pending authenticated testing.
- Existing web authentication/CSRF logic is retained. WebView cookies are flushed on page completion/stop, app backups are disabled, and no credential is embedded in the APK. Sign in with the existing OLE account manually.
- Native features include app icon, system-bar/keyboard insets, back navigation, loading indication, and an offline retry overlay. There are no native push/background focus services, phone AI, incoming-call integration or health tracking yet.

## Validation evidence and cleanup

Both `adb install -r` operations returned Success; `am start -W` returned Status ok; both app processes were alive with no entries in the inspected per-process crash buffer. Screenshots/UI dumps under ignored `output/android/` show sign-in. On Redmi, removing just its reverse mapping produced the offline overlay; restoring the mapping and tapping Try again recovered the sign-in screen. The reconnect script discovered/connected both phones. XML/source boundary self-checks passed. No full application suite rerun is claimed for this packaging change.

Only app-verification PNG/XML files created in the phones' Downloads directories were removed after retrieval. No pre-existing phone files were removed. Local private evidence remains ignored.

Rollback, **only when requested**: `adb -s <current-endpoint> uninstall online.tdklab.ascend.dev` removes this package and its local session; OLE account/data remains. `adb -s <current-endpoint> reverse --remove tcp:18080` removes its development forwarding only. Do not use `adb reverse --remove-all` or clear unrelated packages.

Next: authenticated usability/CV/session checks, then a reviewed HTTPS OLE access route for independence from desktop/ADB. Contact/health/audio/calling capabilities require their own implementation and permissions; this package does not claim them.

References: [Android WebView guide](https://developer.android.com/develop/ui/views/layout/webapps/webview), [WebView file-access boundaries](https://developer.android.com/privacy-and-security/risks/webview-unsafe-file-inclusion), [ADB wireless debugging/install](https://developer.android.com/tools/adb), [WebChromeClient file chooser](https://developer.android.com/reference/android/webkit/WebChromeClient).
# Current voice build — 2026-11-15

`0.2.0-internet-voice` / versionCode2 adds **RECORD_AUDIO**, requested only after an explicit Answer/tap-to-speak interaction. WebView grants audio only for its exact `http://127.0.0.1:18080` origin after the OS grant; camera/other origins remain denied. No contact/SMS/native AI/phone-call permissions. Audio capture stops on hangup and app backgrounding. This is foreground voice support, not native background call delivery.

APK SHA256: `FEF0DDC2A689932B5CB15FEDBC950F4E8E6298C06CE3AA12DD54317ABEB285F3`. Build/signature verification and `adb install -r` succeeded on both Redmi and Pixel without clearing data. Redmi launch/version2 confirmed; Pixel subsequently disconnected from wireless ADB, so its later launch/physical audio verification remains pending. Both were locked during inspection. Never bypass their lock screen or claim a human microphone/speaker test from synthetic browser audio.

See [current voice implementation](../../docs/implementation/INTERNET_CALLING_2026-11-15.md). The older shell/version1 records below describe the original INTERNET-only package. `build.ps1` now explicitly loads both .NET compression assemblies for Windows PowerShell5.


## Automatic reconnect (2026-12-15)

`phone_link.py` runs under `deploy/desktop/standby.ps1` (log: `output/runtime/desktop/phone-link.log`). Every 30 s it checks both phones on adb server port 5038; a missing phone is probed at most every 2 minutes on its own address (TCP 30000-49999), because adb's mDNS discovery finds nothing on this PC. It connects, then restores only `tcp:18080`. It never pairs or changes phone settings.

- Test: Redmi disconnected and its forwarding removed; the script reconnected it and the phone got `ready` from Ascend. Pixel linked after re-pairing. A real Wi-Fi leave/return was not tested.
- Pixel had silently stopped trusting the PC: Android revokes wireless-debugging trust after 7 days unused (`adb_allowed_connection_time` = 604800000). Re-paired 2026-12-15 with the owner's code. Turning on **Developer options > Disable adb authorization timeout** on each phone avoids this; left to the owner.
- Still needs wireless debugging switched on. If a phone turns it off (some do after a reboot or leaving Wi-Fi), switch it back on; the script then reconnects within about 2 minutes.
