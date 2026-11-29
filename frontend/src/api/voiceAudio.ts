import { issues } from "./client";

let ringContext: AudioContext | null = null;
export function prepareCallAudio() {
  if (typeof AudioContext === "undefined") return;
  try { ringContext ??= new AudioContext(); void ringContext.resume().catch(() => undefined); } catch { /* visual incoming call still works */ }
}
export function ringCall(): () => void {
  prepareCallAudio(); // server-triggered calls also need a context; browsers may still require a gesture
  const tone = () => {
    const context = ringContext;
    if (!context || context.state !== "running") return;
    const oscillator = context.createOscillator(), gain = context.createGain(), at = context.currentTime;
    oscillator.frequency.value = 440;
    gain.gain.setValueAtTime(0, at); gain.gain.linearRampToValueAtTime(.06, at + .02);
    gain.gain.setValueAtTime(.06, at + .65); gain.gain.linearRampToValueAtTime(0, at + .7);
    oscillator.connect(gain); gain.connect(context.destination); oscillator.start(at); oscillator.stop(at + .71);
    oscillator.onended = () => { oscillator.disconnect(); gain.disconnect(); };
  };
  tone(); const timer = setInterval(tone, 2500);
  return () => { clearInterval(timer); if (ringContext?.state === "running") void ringContext.suspend().catch(() => undefined); };
}

// Browser audio stays transient. The backend accepts only bounded 16 kHz mono PCM WAV.
export function pcmWav(samples: Float32Array, sampleRate: number): string {
  const length = Math.floor(samples.length * 16000 / sampleRate);
  const raw = new ArrayBuffer(44 + length * 2);
  const out = new DataView(raw);
  const label = (at: number, text: string) => [...text].forEach((c, i) => out.setUint8(at + i, c.charCodeAt(0)));
  label(0, "RIFF"); out.setUint32(4, 36 + length * 2, true); label(8, "WAVE"); label(12, "fmt ");
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, 16000, true); out.setUint32(28, 32000, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true);
  label(36, "data"); out.setUint32(40, length * 2, true);
  for (let i = 0; i < length; i++) {
    const from = Math.floor(i * sampleRate / 16000), to = Math.max(from + 1, Math.floor((i + 1) * sampleRate / 16000));
    let sum = 0; for (let j = from; j < to; j++) sum += samples[j] ?? 0;
    const value = Math.max(-1, Math.min(1, sum / (to - from)));
    out.setInt16(44 + i * 2, value < 0 ? value * 32768 : value * 32767, true);
  }
  let encoded = "";
  const bytes = new Uint8Array(raw);
  for (let i = 0; i < bytes.length; i += 8192) encoded += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(encoded);
}

export async function recordedWav(blob: Blob): Promise<string> {
  const context = new AudioContext();
  try {
    const buffer = await context.decodeAudioData(await blob.arrayBuffer());
    if (buffer.duration > 20.1) throw new Error("Speak for at most 20 seconds, then try again.");
    return pcmWav(buffer.getChannelData(0), buffer.sampleRate);
  } finally { await context.close(); }
}
export function voiceIssue(error: unknown): string {
  const name = error && typeof error === "object" && "name" in error ? String(error.name) : "";
  const messages: Record<string, string> = {
    NotAllowedError: "Microphone or audio permission was denied. Allow Ascend audio and try again.",
    NotFoundError: "No microphone is available on this device.",
    NotReadableError: "The microphone couldn't start on this device. No audio was sent.",
    EncodingError: "This audio clip couldn't be read. Try a shorter recording.",
  };
  if (messages[name]) return messages[name];
  if (error instanceof Error && (error.message.startsWith("Speak for at most") || error.message.startsWith("Microphone access needs"))) return error.message;
  return issues(error);
}

