import { useEffect, useState } from "react";
import { STORAGE_PREFIX } from "../api/deployment";

type InstallEvent = Event & { prompt: () => Promise<unknown> };
const KEY = `${STORAGE_PREFIX}install-dismissed`;
const dismissed = () => { try { return localStorage.getItem(KEY) === "1"; } catch { return false; } };
// only iOS defines navigator.standalone; it has no install event, so visitors get the manual steps
const iosBrowser = () => (navigator as { standalone?: boolean }).standalone === false;

/** Asks a visitor once whether they want the app. Shows nothing when installed or when the browser can't install it. */
export default function InstallPrompt() {
  const [event, setEvent] = useState<InstallEvent | null>(null);
  const [hidden, setHidden] = useState(dismissed);
  useEffect(() => {
    const ready = (e: Event) => { e.preventDefault(); setEvent(e as InstallEvent); };
    const installed = () => setHidden(true);
    window.addEventListener("beforeinstallprompt", ready);
    window.addEventListener("appinstalled", installed);
    return () => { window.removeEventListener("beforeinstallprompt", ready); window.removeEventListener("appinstalled", installed); };
  }, []);
  if (hidden || (!event && !iosBrowser())) return null;
  const notNow = () => { try { localStorage.setItem(KEY, "1"); } catch { /* private mode: ask again next visit */ } setHidden(true); };
  return (
    <div className="banner row" style={{ margin: 8 }} role="region" aria-label="Install Ascend">
      <span style={{ flex: "1 1 220px" }}><b>Want Ascend as an app?</b> {event ? "It opens from your home screen or desktop." : "Tap Share, then Add to Home Screen."}</span>
      {event && <button className="btn primary sm" onClick={() => { setEvent(null); void event.prompt(); }}>Install</button>}
      <button className="btn ghost sm" onClick={notNow}>Not now</button>
    </div>
  );
}
