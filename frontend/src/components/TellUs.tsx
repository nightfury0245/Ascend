import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { api, issues } from "../api/client";
import { Sheet } from "../flows/QuestFlow";
import { Seg, useToast } from "./ui";

type Kind = "problem" | "idea" | "liked";
const KINDS: { value: Kind; label: string }[] = [{ value: "problem", label: "Something’s off" }, { value: "idea", label: "An idea" }, { value: "liked", label: "I liked this" }];

/** Only the first part of the address is sent, so a note never carries an id. */
export const screenName = (pathname: string) => (pathname.split("/")[1] || "status").replace(/[^a-z]/g, "").slice(0, 24) || "status";

export default function TellUs({ screen }: { screen?: string }) {
  const { pathname } = useLocation();
  const nav = useNavigate();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [kind, setKind] = useState<Kind>("problem");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try {
      const r = await api<{ safety: { help_card: boolean } }>("/feedback", { method: "POST", body: { kind, screen: screen ?? screenName(pathname), note } });
      setNote(""); setOpen(false);
      if (r.safety.help_card) nav("/help"); else toast("Sent. Thank you.");
    } catch (e) { toast(issues(e), true); } finally { setBusy(false); }
  };
  return (
    <>
      <div className="tellus"><button type="button" className="btn ghost sm" onClick={() => setOpen(true)}>Tell us what you think</button></div>
      {open && (
        <Sheet title="Tell us" onClose={() => setOpen(false)}>
          <p className="small dim" style={{ margin: 0 }}>Goes to the founders with your name and this screen’s name.</p>
          <Seg<Kind> label="What kind of note" value={kind} options={KINDS} onChange={setKind} full />
          <div className="field"><label htmlFor="tell">Your note</label>
            <textarea id="tell" rows={5} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} placeholder="A few words is plenty." /></div>
          <div><button type="button" className="btn primary" disabled={busy || !note.trim()} onClick={send}>{busy ? "Sending…" : "Send"}</button></div>
        </Sheet>)}
    </>
  );
}
