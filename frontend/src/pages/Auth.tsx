import { useState, type FormEvent } from "react";
import { api, issues, setAccessToken } from "../api/client";
import { Sigil } from "../components/ui";

export default function AuthScreen({ setup, registrationOpen = false, onDone }: { setup: boolean; registrationOpen?: boolean; onDone: () => Promise<void> }) {
  const [creating, setCreating] = useState(setup);
  const canRegister = setup || registrationOpen;
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const device = { kind: "web", name: navigator.userAgent.includes("Mobile") ? "Phone browser" : "Browser" };
      const body = creating ? { email, password, display_name: name, timezone: tz, device } : { email, password, device };
      const res = await api<{ access_token: string }>(creating ? "/auth/setup" : "/auth/login", { method: "POST", body, auth: false });
      setAccessToken(res.access_token);
      await onDone();
    } catch (err) {
      setError(issues(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="center">
      <div className="card narrow">
        <section className="win">
          <div className="winhead"><span className="gem" /><h2>{creating ? "Sign up" : "Sign in"}</h2></div>
          <form className="winbody stack" onSubmit={submit} style={{ padding: 26 }}>
            <div className="row"><Sigil /><span className="mono small" style={{ color: "var(--accent)" }}>{creating ? "[System] Your next chapter starts here." : "[System] Your next step is waiting."}</span></div>
            <h1 className="h1">{creating ? "Create your Player" : "Welcome back"}</h1>
            {creating && <p className="lede" style={{ margin: 0 }}>Create your account, then choose your first direction.</p>}
            {creating && (
              <div className="field"><label htmlFor="name">Your name</label>
                <input id="name" type="text" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" /></div>
            )}
            <div className="field"><label htmlFor="email">Email</label>
              <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></div>
            <div className="field"><label htmlFor="password">Password</label>
              <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={creating ? 8 : 1}
                autoComplete={creating ? "new-password" : "current-password"} />
              {creating && <span className="hint">At least 8 characters. A passphrase works well.</span>}</div>
            {error && <p className="err" role="alert">{error}</p>}
            <button className="btn primary lg" type="submit" disabled={busy || (creating && !canRegister)}>{busy ? "One moment…" : creating ? "Create Player" : "Sign in"}</button>
            <p className="small" style={{ margin: 0 }}>{creating ? "Already have an account? " : "New to Ascend? "}
              <button type="button" className="btn ghost sm" disabled={busy || (!creating && !canRegister)} onClick={() => { setCreating(!creating); setPassword(""); setError(null); }}>{creating ? "Sign in" : "Sign up"}</button></p>
            {!canRegister && <p className="tiny dim">Account creation is closed on this server.</p>}
            {creating && <p className="tiny faint" style={{ margin: 0 }}>Timezone detected: {tz}. You can change it later.</p>}
          </form>
        </section>
      </div>
    </div>
  );
}
