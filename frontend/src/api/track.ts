/* First-session interaction ledger client (docs/data/INTERACTION_TELEMETRY_CONTRACT.md).
   Named product interactions only: never input values, free text, coordinates or page content. */
import { api, newKey } from "./client";
import { storageKey } from "./deployment";

export type TrackEvent = {
  event_name: string; screen_id: string; result?: string; cta_id?: string; reason_code?: string;
  subject_type?: "quest" | "goal"; subject_id?: string; context?: Record<string, string>;
};

const store = (() => { try { return window.sessionStorage; } catch { return null; } })();
const read = (k: string) => { try { return store?.getItem(storageKey(k)) ?? null; } catch { return null; } };
const write = (k: string, v: string) => { try { store?.setItem(storageKey(k), v); } catch { /* private mode: in-memory only */ } };

let sessionId = read("ps_journey") ?? newKey();
write("ps_journey", sessionId);
let sequence = Number(read("ps_journey_seq") ?? "0");

/** Build one event with the next sequence number (exported for the mission endpoint, which records it itself). */
export function envelope(e: TrackEvent) {
  sequence += 1;
  write("ps_journey_seq", String(sequence));
  return { event_id: newKey(), session_id: sessionId, sequence, occurred_at: new Date().toISOString(), result: "shown", ...e };
}

/** Send one event. Telemetry never blocks or breaks the product: failures resolve to null. */
export async function track(e: TrackEvent): Promise<{ stage: string } | null> {
  try { return await api<{ stage: string }>("/interactions", { method: "POST", body: envelope(e) }); }
  catch { return null; }
}

let journeyQuest: string | null = null;
/** Only the Act I quest is tracked; other quests are not part of the first-session ledger. */
export function setJourneyQuest(id: string | null) { journeyQuest = id; }

export function trackQuest(event_name: string, screen_id: string, questId: string, context: Record<string, string> = {}) {
  if (questId !== journeyQuest) return;
  void track({ event_name, screen_id, subject_type: "quest", subject_id: questId, context });
}

export function resetJourneyForTests() { sessionId = newKey(); sequence = 0; }
