import { useEffect, useState } from "react";
import { api } from "../api/client";

/** Shown before signing up and under Player → Your data. Every line must stay true of the running app: change
    PRIVACY_VERSION on the server when the meaning changes. */
export default function PrivacyNote({ ai }: { ai?: boolean }) {
  const [on, setOn] = useState(ai);
  useEffect(() => {
    if (ai !== undefined) return;
    void Promise.resolve(api<{ ai?: boolean }>("/auth/status", { auth: false })).then((s) => setOn(s?.ai), () => undefined);
  }, [ai]);
  return (
    <ul className="small" style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6 }}>
      <li><b>What’s kept:</b> your name, email and what you put into Ascend, such as goals, quests and notes. It also keeps which buttons you use, never what you type, to see what’s confusing.</li>
      <li><b>Who can see it:</b> the founders, Dheeraj and Olevester, run the server, so they can reach what’s stored. They read the notes you send with “Tell us”.</li>
      {on !== undefined && <li><b>AI:</b> {on ? "it’s on. Some of what you write is sent to an AI model to make suggestions." : "it’s off. Nothing you write is sent to an AI model."}</li>}
      <li><b>Leaving:</b> download everything or delete your account any time, under Player. Backups are kept for about two weeks, so deleted data can stay in them until then.</li>
    </ul>
  );
}
