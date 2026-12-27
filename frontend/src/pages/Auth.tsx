import { useState, type FormEvent, type ReactNode } from "react";
import { api, issues, setAccessToken } from "../api/client";
import PrivacyNote from "../components/PrivacyNote";
import { Sigil } from "../components/ui";

export type AuthOptions = { registration_open: boolean; invite_only?: boolean; password_reset?: boolean; privacy_version?: string; ai?: boolean };
type Mode = "in" | "up" | "reset";

/** An invite link carries its code after the #, which browsers never send to a server. */
export const inviteFrom = (hash: string) => decodeURIComponent(/[#&]invite=([^&]*)/.exec(hash)?.[1] ?? "").slice(0, 40);

const HEAD: Record<Mode, { win: string; line: string; title: string }> = {
  in: { win: "Sign in", line: "[System] Your next step is waiting.", title: "Welcome back" },
  up: { win: "Sign up", line: "[System] Your next chapter starts here.", title: "Create your Player" },
  reset: { win: "New password", line: "[System] Let’s get you back in.", title: "Set a new password" },
};

export default function AuthScreen({ setup, options, onDone }: { setup: boolean; options: AuthOptions; onDone: () => Promise<void> }) {
  const inviteOnly = !!options.invite_only;
  const canRegister = setup || options.registration_open || inviteOnly;
  const [invite, setInvite] = useState(() => inviteOnly ? inviteFrom(window.location.hash) : "");
  const [mode, setMode] = useState<Mode>(() => (setup && !inviteOnly) || (inviteOnly && inviteFrom(window.location.hash)) ? "up" : "in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [again, setAgain] = useState("");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [read, setRead] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata";
  const go = (m: Mode) => { setMode(m); setPassword(""); setAgain(""); setError(null); setDone(null); };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (mode === "reset" && password !== again) { setError("The two passwords don’t match yet."); return; }
    setBusy(true);
    setError(null);
    try {
      if (mode === "reset") {
        await api("/auth/password-reset", { method: "POST", body: { email, code, new_password: password }, auth: false });
        setMode("in"); setPassword(""); setAgain(""); setCode("");
        setDone("Password changed. Sign in with your new password.");
        return;
      }
      const device = { kind: "web", name: navigator.userAgent.includes("Mobile") ? "Phone browser" : "Browser" };
      const body = mode === "up"
        ? { email, password, display_name: name, timezone: tz, device, ...(inviteOnly ? { invite_code: invite } : {}), privacy_version: options.privacy_version }
        : { email, password, device };
      const res = await api<{ access_token: string }>(mode === "up" ? "/auth/setup" : "/auth/login", { method: "POST", body, auth: false });
      if (window.location.hash.includes("invite=")) window.history.replaceState(null, "", window.location.pathname);
      setAccessToken(res.access_token);
      await onDone();
    } catch (err) {
      setError(issues(err));
    } finally {
      setBusy(false);
    }
  };

  const h = HEAD[mode], fresh = mode !== "in";
  const swap = (text: string, label: string, m: Mode): ReactNode => (
    <p className="small" style={{ margin: 0 }}>{text} <button type="button" className="btn ghost sm" disabled={busy} onClick={() => go(m)}>{label}</button></p>);
  return (
    <div className="center">
      <div className="card narrow">
        <section className="win">
          <div className="winhead"><span className="gem" /><h2>{h.win}</h2></div>
          <form className="winbody stack" onSubmit={submit} style={{ padding: 26 }}>
            <div className="row"><Sigil /><span className="mono small" style={{ color: "var(--accent)" }}>{h.line}</span></div>
            <h1 className="h1">{h.title}</h1>
            {done && <p className="small" role="status" style={{ margin: 0 }}>{done}</p>}
            {mode === "up" && inviteOnly && (
              <div className="field"><label htmlFor="invite">Invite code</label>
                <input id="invite" type="text" value={invite} onChange={(e) => setInvite(e.target.value)} required maxLength={40} autoComplete="off" autoCapitalize="characters" spellCheck={false} />
                <span className="hint">From the person who invited you.</span></div>)}
            {mode === "up" && (
              <div className="field"><label htmlFor="name">Your name</label>
                <input id="name" type="text" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" /></div>
            )}
            <div className="field"><label htmlFor="email">Email</label>
              <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></div>
            {mode === "reset" && (
              <div className="field"><label htmlFor="code">One-time code</label>
                <input id="code" type="text" value={code} onChange={(e) => setCode(e.target.value)} required maxLength={40} autoComplete="one-time-code" autoCapitalize="characters" spellCheck={false} />
                <span className="hint">Ask the person who invited you. They’ll send you one.</span></div>)}
            <div className="field"><label htmlFor="password">{mode === "reset" ? "New password" : "Password"}</label>
              <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={fresh ? 8 : 1}
                autoComplete={fresh ? "new-password" : "current-password"} />
              {fresh && <span className="hint">At least 8 characters. A passphrase works well.</span>}</div>
            {mode === "reset" && (
              <div className="field"><label htmlFor="again">New password again</label>
                <input id="again" type="password" value={again} onChange={(e) => setAgain(e.target.value)} required minLength={8} autoComplete="new-password" /></div>)}
            {mode === "up" && (
              <div className="stack" style={{ gap: 10 }}>
                <h2 className="h2" style={{ fontSize: 15, margin: 0 }}>Your data, in short</h2>
                <PrivacyNote ai={!!options.ai} />
                <label className="small row" style={{ gap: 10, flexWrap: "nowrap", minHeight: 44 }}><input type="checkbox" checked={read} onChange={(e) => setRead(e.target.checked)} required /> I’ve read this</label>
              </div>)}
            {error && <p className="err" role="alert">{error}</p>}
            <button className="btn primary lg" type="submit" disabled={busy || (mode === "up" && !canRegister)}>{busy ? "One moment…" : mode === "up" ? "Create Player" : mode === "reset" ? "Save new password" : "Sign in"}</button>
            {mode === "in" && options.password_reset && swap("Can’t get in?", "Forgot password", "reset")}
            {mode === "in" && canRegister && swap(inviteOnly ? "Have an invite?" : "New to Ascend?", "Sign up", "up")}
            {mode !== "in" && swap(mode === "up" ? "Already have an account?" : "Remembered it?", "Sign in", "in")}
            {!canRegister && <p className="tiny dim">Account creation is closed on this server.</p>}
            {mode === "up" && <p className="tiny faint" style={{ margin: 0 }}>Timezone detected: {tz}. You can change it later.</p>}
          </form>
        </section>
      </div>
    </div>
  );
}
