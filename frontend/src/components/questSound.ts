import { storageKey } from "../api/deployment";
export const QUEST_SOUND_KEY = storageKey("ps_quest_sound");
let context: AudioContext | null = null;
const played = new Set<string>();
export const questSoundEnabled = () => { try { return localStorage.getItem(QUEST_SOUND_KEY) !== "off"; } catch { return false; } };
export function prepareQuestSound() {
  if (!questSoundEnabled() || typeof AudioContext === "undefined") return;
  try { context ??= new AudioContext(); void context.resume().catch(() => undefined); } catch { /* audio unavailable */ }
}
export function playQuestSound(questId: string) {
  if (!questSoundEnabled() || !context || context.state !== "running" || played.has(questId)) return;
  played.add(questId);
  const now = context.currentTime;
  const tone = context.createOscillator();
  const volume = context.createGain();
  tone.type = "sine";
  tone.frequency.setValueAtTime(660, now);
  tone.frequency.setValueAtTime(880, now + 0.09);
  volume.gain.setValueAtTime(0.0001, now);
  volume.gain.exponentialRampToValueAtTime(0.08, now + 0.015);
  volume.gain.exponentialRampToValueAtTime(0.0001, now + 0.35);
  tone.connect(volume); volume.connect(context.destination);
  tone.start(now); tone.stop(now + 0.36);
  tone.onended = () => { tone.disconnect(); volume.disconnect(); };
}
