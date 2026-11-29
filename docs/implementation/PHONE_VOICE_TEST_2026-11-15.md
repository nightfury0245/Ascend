# Native phone voice check and demo

**ID:** `IMPL-PHONE-VOICE-001` · **Date:**2026-11-15 · **Authority:** operator unlocked a phone, supplied Redmi's changed wireless-debugging port, then explicitly requested that the agent create a demo account and do setup. This supersedes the earlier “leave main empty for owner signup” boundary for **one clearly labelled demo only**. No real account reset or replacement.

Work began2026-11-15; final handoff/healthy-runtime check crossed into2026-11-16, Asia/Kolkata. The dated filename/log ID retain the start date.

## Demo and connection

- OLE personal app now contains **Ascend Voice Demo**, with synthetic Career profile,15-minute budget and no invented achievement. Its credentials are randomly generated and stored only in ignored `output/runtime/phone-audio/demo-credentials.json`; never copy them into docs/logs. Keep the account for operator testing; do not silently remove/reset it. Redmi is signed in and session survived APK updates.
- Personal route remains phone127.0.0.1:18080 → desktop18080 → OLE8080. No A database copy or Alpha change. A/B archival boundaries remain unchanged.
- Redmi's oldTLS39335 refused connection; operator supplied **39215** on192.168.1.3. Pixel rediscovered on192.168.1.10:43919. Ports are observations, not permanent config; use `mobile/android/connect.ps1`/advertised TLS address. No new pairing/lock bypass.
- A combined earlier build/install/deep-link test-launch command was rejected by automatic review without a specific reason. It never ran; proposed deep-link code was reverted. The existing app was used instead. Later narrowly scoped, identified audio-bug APK updates succeeded. No staging-route switch or deep-link feature shipped.

## Failures found on real hardware

1. **Microphone routing:** v0.2.0 declared RECORD_AUDIO and Android had already granted it, but WebView capture failed. App-scoped Chromium logs said `Unable to select communication device!`. Chromium's audio manager requires **MODIFY_AUDIO_SETTINGS** as well; see [Chromium source](https://chromium.googlesource.com/chromium/src/media/+/master/audio/android/audio_manager_android.cc). Added this normal audio-routing permission; no contacts/SMS/telephone permissions, volume/privacy changes or blanket mic grant. v0.2.1 then opened capture successfully.
2. **Delayed audio:** the first live recorded turn returned a transcript/Strata reply, but automatic playback after the delay failed and the UI hid the cause behind a generic error. Android's [WebSettings](https://developer.android.com/reference/android/webkit/WebSettings#setMediaPlaybackRequiresUserGesture(boolean)) defaults to requiring a media gesture. v0.2.2 permits delayed playback in this **owned-origin-only** WebView. Other sites remain blocked/external; camera, file access, debugging and native JS bridges remain disabled.
3. **Recovery:** frontend retains the latest reply only in call memory and offers **Play reply** if autoplay is blocked. Hangup clears it; replay does not access the microphone. Voice capture failures use allow-listed, useful messages without exposing raw exceptions. Added regression checks for autoplay rejection/replay/no recapture and microphone failure.
4. Incoming server-triggered calls now prepare their ringtone context without needing an earlier “Call me” tap; normal browser gesture policy can still prevent sound. The context is suspended after ringing. Failed/no-speech attempts now refresh the displayed server attempt count instead of looking like free/repeated zero attempts. These are foreground controls, not native background ringing.

## Actual evidence and limits

- Redmi **v0.2.2-voice-playback / code4** installed/launched with existing data/session preserved. Pixel received the same APK; its own microphone/speaker flow was not exercised. APK SHA256 `AD515BBBC2B4CC6BBCCF67AAF8CAD3C15661BD69A2742E80C1144EE48776C367`; signaturesv2/v3 and boundary/build checks passed. Java8/deprecated-API build warnings remain.
- Server-requested owned incoming dialog appeared on the Redmi while Ascend was open; Answer claimed its phone sign-in. Greeting playback transitioned through speaking to “Your turn”; **Play reply** completed and cleared the earlier error. These playback lifecycle observations are not an independent acoustic/loudness measurement or a claim that the owner confirmed hearing it.
- Native AudioRecord start returned0; system app-ops showed running capture, then stopped after19.6seconds. After hangup it was no longer running. No recording persisted. A screenshot of the connected greeting (before user capture) is at ignored `output/runtime/phone-audio/redmi-call-connected.png`.
- The first actual capture produced speech **different from the requested test phrase** and a Strata reply. It is **not** a clean semantic-recognition pass. No captured words are reproduced in this record or retained as a diagnostic recording.
- The next check produced `no_speech`, displayed an actionable message and released capture. There was no clean phrase after the playback fix, so an end-to-end **expected spoken phrase → correct transcription → automatically audible model reply** remains unverified. Do not label these observations as perfect ASR or a completed human conversation trial.
- Frontend **47 passed**, production build passed after fixes; includes recovery/no extra microphone access. Backend unchanged from297 full tests and6 focused internet-call checks; no needless backend-suite rerun. Existing browser synthetic two-turn/cleanup evidence remains separate from hardware observations.

## Handoff

Keep the Redmi signed into the demo, microphone off and no test call left active. Player → **Call Ascend** → **Call me in Ascend** → Answer → Tap to speak. The user can use the demo directly; no provider signup/password setup is needed. Keep both phones on their personal18080 forwarding, not staging A.

Next: one deliberately spoken clean phrase with the owner ready, then compare device speaker/earpiece/headset behavior. Native locked-screen/background delivery, independent HTTPS/mobile-data access, interruption/full duplex, voice quality and retention/usefulness remain future work. Twilio/PSTN stays disabled. [Canonical internet-call implementation](INTERNET_CALLING_2026-11-15.md).
