import { useState, type FormEvent } from "react";
import { api, issues, setAccessToken } from "../api/client";
import { Sigil } from "../components/ui";

export default function AuthScreen({ setup, onDone }: { setup: boolean; onDone: () => Promise<void> }) {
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
      const body = setup ? { email, password, display_name: name, timezone: tz, device } : { email, password, device };
      const res = await api<{ access_token: string }>(setup ? "/auth/setup" : "/auth/login", { method: "POST", body, auth: false });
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
          <div className="winhead"><span className="gem" /><h2>{setup ? "Awakening" : "Sign in"}</h2></div>
          <form className="winbody stack" onSubmit={submit} style={{ padding: 26 }}>
            <div className="row"><Sigil /><span className="mono small" style={{ color: "var(--accent)" }}>{setup ? "[System] A new Player has been detected." : "[System] Player recognised."}</span></div>
            <h1 className="h1">{setup ? "Create your Player" : "Welcome back"}</h1>
            {setup && <p className="lede" style={{ margin: 0 }}>This System has no Player yet. The account you create now is the only one; registration closes after it.</p>}
            {setup && (
              <div className="field"><label htmlFor="name">Your name</label>
                <input id="name" type="text" value={name} onChange={(e) => setName(e.target.value)} required maxLength={80} autoComplete="name" /></div>
            )}
            <div className="field"><label htmlFor="email">Email</label>
              <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></div>
            <div className="field"><label htmlFor="password">Password</label>
              <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={setup ? 10 : 1}
                autoComplete={setup ? "new-password" : "current-password"} />
              {setup && <span className="hint">At least 10 characters. A passphrase works well.</span>}</div>
            {error && <p className="err" role="alert">{error}</p>}
            <button className="btn primary lg" type="submit" disabled={busy}>{busy ? "One moment…" : setup ? "Create Player" : "Sign in"}</button>
            {setup && <p className="tiny faint" style={{ margin: 0 }}>Timezone detected: {tz}. You can change it later.</p>}
          </form>
        </section>
      </div>
    </div>
  );
}
