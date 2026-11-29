import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, issues } from "../api/client";
import { prepareCallAudio } from "../api/voiceAudio";
import type { InternetOverview } from "./InternetCallHost";
import { Win } from "./ui";

export function Calling() {
  const qc = useQueryClient();
  const health = useQuery({ queryKey: ["internet-health"], queryFn: () => api<{ ready: boolean }>("/internet-calls/health"), refetchInterval: 15000 });
  const overview = useQuery({ queryKey: ["internet-calls"], queryFn: () => api<InternetOverview>("/internet-calls") });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const request = async () => {
    prepareCallAudio();
    setBusy(true); setError("");
    try {
      await api("/internet-calls", { method: "POST", body: { speech_consent: true } });
      await qc.invalidateQueries({ queryKey: ["internet-calls"] });
    } catch (e) { setError(issues(e)); } finally { setBusy(false); }
  };
  return <section id="calling"><Win title="Talk to Ascend"><div className="winbody stack">
    <p className="lede">A short conversation for your next step.</p>
    <p className="small">Internet calling inside Ascend. No phone number needed. Keep the app open for this first voice test.</p>
    <p className="tiny dim">Requesting a call lets your Ascend server transcribe your speech and use its AI to reply. Ascend keeps call status and timing, not recordings or conversation history. English voice for now. Wi-Fi/mobile data required.</p>
    <button className="btn primary lg" disabled={busy || !health.data?.ready} onClick={() => void request()}>Call me in Ascend</button>
    {!health.data?.ready && <p role="status">The speech service is offline or warming up. This button becomes available when it is ready.</p>}
    {error && <p className="err" role="alert">{error}</p>}
    {(overview.data?.calls ?? []).filter(c => !["active", "ringing"].includes(c.status)).slice(0, 3).map(c => <p key={c.id} className="tiny dim">Internet call: {c.status} · {c.turns} spoken turns · no XP.</p>)}
    <p className="tiny dim">You control every call. No automatic calls or telephone dialing. Locked-screen/background ringing is not enabled yet.</p>
  </div></Win></section>;
}
