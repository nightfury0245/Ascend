# Internet calling in Ascend A

**Later native update:** [phone test/demo/audio fixes](PHONE_VOICE_TEST_2026-11-15.md), APK0.2.2/code4,47frontend tests. Main now includes the explicitly requested synthetic demo; historical0-player counts below describe the pre-demo state. Hardware capture/playback lifecycle checked; clean-phrase/full audible conversational test remains unverified.

**ID:** `IMPL-INTERNET-001` · **Authority:** operator canceled Twilio onboarding and selected in-app internet calling, 2026-11-15. Twilio signup closed, no account/payment submitted. PSTN dialing stays disabled; existing adapter retained only as historical code.

## Delivery plan

1. Add account-owned, device-claimed ringing/answer/decline/end sessions with expiry and bounded turns. No phone number/provider required; no call grants XP or completes a quest. Keep metadata logs only.
2. OLE-only CPU speech worker: faster-whisper English transcription and eSpeak NG speech. Audio and transcript remain transient; Strata receives only the current spoken turn plus bounded conversation context explicitly supplied for this call. No CV/quest/health data is loaded automatically. No external speech API.
3. A foreground call surface with explicit microphone permission, audible greeting/replies, push-to-talk, mute/end and clear network errors. Transport uses the existing authenticated HTTP route so it works through the current Android/ADB forwarding; this is turn-based audio, not a claim of WebRTC/full-duplex streaming.
4. Android origin-scoped microphone permission; deny camera and other origins. End capture on background/navigation/hangup. Install updates without clearing app/session data.
5. Verify ownership, lifecycle, expiry, concurrency, audio bounds, no reward side effects, model timeout and permission cleanup; benchmark actual synthetic audio→STT→Strata→TTS on OLE. Back up and restore-copy migrate before live changes. Deploy to A and personal app, preserve separate DBs; B archived, Alpha untouched.

## Release limits

Initial scope is English foreground calls while Ascend is open, on the current private connection. Native locked-screen/background delivery, push, independently reachable HTTPS/mobile-data hosting, natural TTS, interruption/full-duplex WebRTC and availability-aware automatic calling are later milestones. A manual “ring this account” test does not establish reliable background delivery or human usefulness. Do not claim these are implemented from a browser/fake-microphone test.

## Implemented and measured

Schema0011 adds `internet_calls`; owned `/internet-calls` routes implement lifecycle, one active call/account, device claim, expiry,12 attempted turns, durable70s turn claim and hangup/result discard. Metadata-only events include failures without raw speech. Account export/deletion follows ownership/cascade rules. No game mutations or external telephone requests.

`voice-audio/` runs on OLE CPU (2CPUs/2GB cap,base.en int8), internal network plus host loopback18091 for A; a separate private key protects speech endpoints. No LAN/public port. Model cache stays on OLE. Startup readiness actually decodes silent WAV/VAD. Transient buffers and eSpeak subprocess stdin avoid recording files/shell interpolation. Pin PyAV<19 with faster-whisper1.2.1: the default install loaded but could not decode audio, matching [upstream issue1589](https://github.com/SYSTRAN/faster-whisper/issues/1589).

Frontend: Player → Call Ascend → Call me in Ascend → Answer/Decline. Foreground incoming dialog and browser ringtone after a user gesture, subject to audio policy. Answer requests microphone permission and immediately stops its permission-test stream. **Tap to speak** records; **Send voice** stops capture and submits; automatic cutoff19.5s. Replies play WAV and display transient dialogue. Hangup/background/teardown stop capture/playback. This is turn-based HTTP over the existing private connection, not native background calling/WebRTC.

Android: version2 grants audio only for its exact owned origin after OS permission; camera/other origins denied. APK installed on both phones without clearing data; [native evidence](../../mobile/android/README.md). Physical audio remains pending: phones were locked and Pixel later stopped advertising wireless debugging. Redmi launch/version confirmed. No lock bypass or blanket permission grant.

### Validation and failure corrections

- Full OLE PostgreSQL suite: **297 passed**. After final model-context/call-poll-lock changes, **6 internet-call integration tests** passed again. Frontend: **45 passed**, production build passed. APK compile/signature checks/install passed. Dependency deprecation warnings remain.
- Tests cover ownership, answering sign-in/device claim, consent, duplicate-start resume, decline/expiry/end, busy rejection, hangup during model work, bounded WAV, invalid-JSON/thinking handling, metadata-only export and zero XP/evidence/PSTN effects.
- Real worker probes: absent key401, malformed WAV422, silence produces empty transcript rather than hallucinated text.
- Initial3synthetic audio→Strata→speech turns:17.280s,6.571s,7.137s. ASR1.5–1.9s; slowest stage Strata15.301s. Samples do not establish tail latency.
- Multi-turn testing exposed Strata502 `structured_output_failed`: ordinary assistant history could break JSON output despite `response_format`. Fixed by sending bounded recent dialogue/current speech as one data envelope, separate from the system/output contract. **5/5 final synthetic cases** returned real Strata replies:5.202s,5.006s,5.613s,5.622s,5.794s; median5.613s. Cases: interview, procrastination, injury refusal, follow-up context, unearned-reward request. No tools/rewards executed. ASR missed “knee” in the synthetic injury sample; accuracy is not assumed adequate for health decisions.
- A proxy briefly failed during rollout: an encoded-shell replacement produced invalid `175s` syntax. Restored its archived config, applied literal substitution, validated in a disposable `nginx -t`, then recreated/confirmed A healthy. Main remained available. Microphone/self, blob-audio policies and75s API timeout are configured; no camera permission added.

### Data preservation and operator evidence

Private OLE archive `C:\Users\Oleve\AscendArchives\Internet-20261115`: independent pre0011 dumps/private configs/release manifest. Main SHA256 `52C8A07FCDFF85D5AA5899B25B3D0D9D872F4708483C2972AC3E5CAC341211CD`; A `84FE43055E66D7482CE23298F9DFAFF9D0969F628D7FD8F1FE2079E76FE48F41`. Each restored into its own `player_internet_restorecheck`, then candidate0010→0011 migration verified before live rollout. Main0players/0quests and A1player/1quest preserved. No reset, merge, B revival, desktop Docker or Alpha change.

OLE evidence: `C:\Users\Oleve\Ascend\deploy\internet-evidence`. `audio-engine-context-fix/strata-input-output.json` contains exact **synthetic** messages/outputs without credential headers; sibling WAV/JSON contain synthetic inputs/transcripts/replies/timing. Ordinary calls persist metadata only. Logs distinguish initial failures from corrected passes.

Sources: [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Android WebView permissions](https://developer.android.com/reference/android/webkit/PermissionRequest), [future WebRTC relays](https://webrtc.org/getting-started/turn-server), [Android native calling layer](https://developer.android.com/develop/connectivity/telecom/voip-app).

### Final browser and runtime evidence

Real Chromium capture pipeline used a named synthetic WAV as its fake microphone, not a human microphone. Two consecutive turns both returned `source:strata`, at8.012s and5.880s, with Python interview replies and browser audio playback. 390×844 no horizontal overflow. Hangup ended **all tracked MediaStreamTracks**. A separate hangup while recording produced **zero turn submissions** and ended all tracks; Decline never opened capture. Local logs/screenshots: `output/runtime/consolidation/browser-voice-final.log`, `browser-voice-cleanup.log`, `internet-speaking.png`, `internet-ringing.png`. New replies scroll into view; 45frontend tests/build repeated after this small UI fix.

Both OLE app/backends/webs/speech service healthy at rollout, live DBs0011 with unchanged player/quest counts and A0XP. PSTN worker exited/restart=no; B containers remain exited/restart=no. Private immutable release tags `ascend-internet-v1-{backend,web,audio}:20261115`; actual image IDs/source checksum in the OLE archive manifest. Audio versions: faster-whisper1.2.1,PyAV18.1.0,CTranslate2 4.9.0; base.en model revision `3d3d5dee26484f91867d81cb899cfcf72b96be6c`. Resolved dependencies are retained in private evidence.

Use [A preview](http://localhost:18082/preview/) then Player → Call Ascend; [personal app](http://127.0.0.1:18080/) keeps its own signup/account. Do not point a real phone at synthetic A data without marking it as a test and restoring its personal route afterward. The current phone app continues to use personal18080 via ADB/SSH; no number/provider signup needed. Physical hardware verification is pending unlock/reconnect. Background delivery/mobile-data independence/natural speech/full duplex remain future work.
