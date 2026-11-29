import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api, issues } from "../api/client";
import { recordedWav, ringCall, voiceIssue } from "../api/voiceAudio";

export interface InternetCall { id: string; status: string; turns: number; awards_xp: false }
export interface InternetOverview { configured: boolean; calls: InternetCall[] }
interface Reply extends InternetCall { transcript?: string; reply: string; source?: string; audio: string }

export default function InternetCallHost() {
  const qc = useQueryClient();
  const overview = useQuery({ queryKey: ["internet-calls"], queryFn: () => api<InternetOverview>("/internet-calls"), refetchInterval: 3000, refetchIntervalInBackground: false });
  const [connected, setConnected] = useState<InternetCall | null>(null);
  const [error, setError] = useState("");
  const [phase, setPhase] = useState("Ready");
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [hasReply, setHasReply] = useState(false);
  const [lines, setLines] = useState<{ role: "user" | "assistant"; content: string }[]>([]);
  const id = useRef<string | null>(null);
  const epoch = useRef(0);
  const stream = useRef<MediaStream | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const sound = useRef<HTMLAudioElement | null>(null);
  const lastReply = useRef<{audio: string; callId: string} | null>(null);
  const dialogue = useRef<HTMLDivElement | null>(null);
  const url = useRef("");
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const request = useRef<AbortController | null>(null);
  const ringing = overview.data?.calls?.find(c => c.status === "ringing");
  const remoteActive = overview.data?.calls?.find(c => c.status === "active");
  useEffect(() => { if (dialogue.current) dialogue.current.scrollTop = dialogue.current.scrollHeight; }, [lines]);
  useEffect(() => ringing && !busy && !connected ? ringCall() : undefined, [ringing?.id, busy, connected?.id]);
  const refresh = () => qc.invalidateQueries({ queryKey: ["internet-calls"] });
  const stopAudio = () => {
    clearTimeout(timer.current);
    if (recorder.current?.state === "recording") { recorder.current.onstop = null; recorder.current.stop(); }
    recorder.current = null;
    stream.current?.getTracks().forEach(t => t.stop()); stream.current = null;
    sound.current?.pause(); sound.current = null;
    lastReply.current = null;
    if (url.current) URL.revokeObjectURL(url.current); url.current = "";
    request.current?.abort(); request.current = null;
  };
  const hangup = async (callId = id.current) => {
    epoch.current++;
    id.current = null; stopAudio(); setConnected(null); setRecording(false); setBusy(false); setLines([]);
    try { if (callId) await api(`/internet-calls/${callId}/end`, { method: "POST" }); }
    catch (e) { setError(issues(e)); }
    void refresh();
  };
  useEffect(() => {
    const hide = () => { if (document.hidden && id.current) void hangup(); };
    document.addEventListener("visibilitychange", hide);
    return () => { epoch.current++; document.removeEventListener("visibilitychange", hide); const current = id.current; id.current = null; stopAudio(); if (current) void api(`/internet-calls/${current}/end`, { method: "POST" }).catch(() => undefined); };
  }, []);
  useEffect(() => {
    const current = overview.data?.calls?.find(c => c.id === id.current);
    if (current?.status === "active") setConnected(old => old && old.turns !== current.turns ? { ...old, turns: current.turns } : old);
    if (current && current.status !== "active") { id.current = null; stopAudio(); setConnected(null); setRecording(false); setBusy(false); setLines([]); }
  }, [overview.data]);
  const play = async (audio: string, callId: string) => {
    if (id.current !== callId) return;
    lastReply.current = { audio, callId }; setHasReply(true);
    sound.current?.pause();
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = URL.createObjectURL(new Blob([Uint8Array.from(atob(audio), c => c.charCodeAt(0))], { type: "audio/wav" }));
    const player = new Audio(url.current); sound.current = player;
    setPhase("Ascend is speaking");
    player.onended = () => { if (id.current === callId) { setPhase("Your turn"); setBusy(false); } };
    player.onerror = () => { if (id.current === callId) { setBusy(false); setPhase("Your turn"); setError("Audio couldn't play. Tap Play reply to try again, or read the text."); } };
    try { await player.play(); }
    catch { if (id.current === callId) { setBusy(false); setPhase("Your turn"); setError("Your device blocked automatic audio. Tap Play reply to listen."); } }
  };
  const answer = async (call: InternetCall) => {
    const ticket = epoch.current;
    setError(""); setBusy(true);
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error("Microphone access needs a supported browser on HTTPS or the Ascend app.");
      const permission = await navigator.mediaDevices.getUserMedia({ audio: true });
      permission.getTracks().forEach(t => t.stop());
      if (ticket !== epoch.current || document.hidden) { setBusy(false); return; }
      const next = await api<InternetCall>(`/internet-calls/${call.id}/answer`, { method: "POST" });
      if (ticket !== epoch.current || document.hidden) { void hangup(call.id); return; }
      id.current = next.id; setConnected(next); setLines([]); setHasReply(false); setPhase("Connecting audio…"); void refresh();
      const hello = await api<Reply>(`/internet-calls/${call.id}/greeting`, { method: "POST" });
      if (id.current !== call.id) return;
      setLines([{ role: "assistant", content: hello.reply }]); await play(hello.audio, call.id);
    } catch (e) { setError(voiceIssue(e)); setBusy(false); setPhase("Your turn"); }
  };
  const talk = async () => {
    const callId = id.current;
    if (!callId || busy) return;
    setError("");
    if (recording) { setRecording(false); recorder.current?.stop(); return; }
    try {
      const mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true }, video: false });
      if (id.current !== callId) { mic.getTracks().forEach(t => t.stop()); return; }
      stream.current = mic;
      const media = new MediaRecorder(mic); recorder.current = media;
      const chunks: Blob[] = [];
      media.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      media.onstop = async () => {
        clearTimeout(timer.current); mic.getTracks().forEach(t => t.stop()); stream.current = null; setRecording(false);
        if (id.current !== callId) return;
        setBusy(true); setPhase("Listening back and preparing your reply…");
        const abort = new AbortController(); request.current = abort;
        try {
          const wav = await recordedWav(new Blob(chunks, { type: media.mimeType }));
          if (id.current !== callId) return;
          const next = await api<Reply>(`/internet-calls/${callId}/turn`, { method: "POST", signal: abort.signal,
            body: { audio: wav, history: lines.slice(-6) } });
          if (id.current !== callId) return;
          if (next.status !== "active") { await hangup(callId); return; }
          setConnected(next); setLines(old => [...old.slice(-4), { role: "user", content: next.transcript! }, { role: "assistant", content: next.reply }]);
          await play(next.audio, callId);
        } catch (e) { if (id.current === callId) { setError(voiceIssue(e)); setBusy(false); setPhase("Your turn"); } }
      };
      media.start(); setRecording(true); setPhase("Listening · up to 20 seconds");
      timer.current = setTimeout(() => { if (media.state === "recording") media.stop(); }, 19500);
    } catch (e) { stream.current?.getTracks().forEach(t => t.stop()); setError(voiceIssue(e)); }
  };
  const visible = connected ?? ringing ?? remoteActive;
  if (!visible) return error ? <div className="internet-call-toast" role="alert">{error}<button className="btn" onClick={() => setError("")}>Dismiss</button></div> : null;
  return <div className="internet-call-overlay"><section className="internet-call-card stack" role="dialog" aria-modal="true" aria-labelledby="internet-call-title">
    <span className="eyebrow">ASCEND · INTERNET CALL</span><h2 id="internet-call-title">{connected ? "Talking with Ascend" : ringing ? "Ascend is calling" : "Call already active"}</h2>
    {connected ? <>
      <p role="status">{phase}</p><p className="tiny dim">English voice test · {connected.turns} / 12 voice attempts · ends if you leave the app.</p>
      <div className="internet-call-lines" ref={dialogue} aria-live="polite">{lines.map((line, i) => <p className="small" key={i}><b>{line.role === "user" ? "You" : "Ascend"}:</b> {line.content}</p>)}</div>
      <button className="btn primary lg" disabled={busy || connected.turns >= 12} onClick={() => void talk()}>{recording ? "Send voice" : "Tap to speak"}</button>
      {hasReply && <button className="btn ghost" disabled={busy || recording} onClick={() => {
        const latest = lastReply.current;
        if (latest && latest.callId === id.current) { setError(""); setBusy(true); void play(latest.audio, latest.callId); }
      }}>Play reply</button>}
      {recording && <p className="tiny">Tap Send voice when finished. The microphone stops before the reply.</p>}
    </> : ringing ? <>
      <p>You requested this call. Answer to talk to your AI assistant over the internet.</p>
      <p className="tiny dim">Your Ascend server processes your speech to prepare AI replies. Microphone permission is requested when you answer; recording starts only when you tap to speak.</p>
      <button className="btn primary lg" disabled={busy} onClick={() => void answer(visible)}>Answer</button>
    </> : <><p>This account has a call active in another tab or device. You can try to rejoin from its original sign-in, or end it.</p><button className="btn" disabled={busy} onClick={() => void answer(visible)}>Rejoin call</button></>}
    <button className="btn" onClick={() => void hangup(visible.id)}>{connected || remoteActive ? "Hang up" : "Decline"}</button>
    {error && <p role="alert" className="err">{error}</p>}
    <p className="tiny dim">No telephone charges. Wi-Fi/mobile data required. Calls earn no XP.</p>
  </section></div>;
}
