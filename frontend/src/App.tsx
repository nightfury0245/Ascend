import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { api, refreshSession, setAccessToken, setSignedOutHandler } from "./api/client";
import { useStatus } from "./api/hooks";
import { clearLegacyScanDrafts, clearScanDrafts } from "./api/scanDraft";
import type { Me } from "./api/types";
import { Icon, Sigil } from "./components/ui";
import { QuestFlowProvider, useQuestFlow } from "./flows/QuestFlow";
import AuthScreen, { type AuthOptions } from "./pages/Auth";
import ChroniclePage from "./pages/Chronicle";
import HelpPage from "./pages/Help";
import LanesPage from "./pages/Lanes";
import LanesUpgrade from "./pages/LanesUpgrade";
import Onboarding, { FirstMission } from "./pages/Onboarding";
import PathPage from "./pages/Path";
import PlayerPage from "./pages/Player";
import QuestsPage from "./pages/Quests";
import ScanPage from "./pages/Scan";
import StatusPage from "./pages/Status";
import PracticePage from "./pages/Practice";
import QuestBuilderPage from "./pages/QuestBuilder";
import TellUs from "./components/TellUs";
import InternetCallHost from "./components/InternetCallHost";

type Phase = { kind: "loading" } | { kind: "signed_out"; setup: boolean; options: AuthOptions } | { kind: "in"; me: Me };

const NAV: [string, string, string][] = [["/", "Status", "status"], ["/lanes", "Lanes", "lanes"], ["/quests", "Quests", "quests"], ["/chronicle", "Chronicle", "chronicle"], ["/player", "Player", "player"]];
const UNDER_QUESTS = ["/build", "/scan", "/practice", "/path"];

export default function App() {
  const [phase, setPhase] = useState<Phase>({ kind: "loading" });
  const [firstRun, setFirstRun] = useState(false);
  const qc = useQueryClient();

  const signedOut = useCallback(async () => {
    setAccessToken(null);
    qc.clear();
    setFirstRun(false);
    const s = await api<{ setup_required: boolean } & AuthOptions>("/auth/status", { auth: false }).catch(() => ({ setup_required: false, registration_open: false }));
    setPhase({ kind: "signed_out", setup: s.setup_required, options: s });
  }, [qc]);

  const signedIn = useCallback(async () => {
    const me = await api<Me>("/me");
    setPhase({ kind: "in", me });
  }, []);

  useEffect(() => {
    clearLegacyScanDrafts();
    setSignedOutHandler(() => { void signedOut(); });
    (async () => { if (await refreshSession()) { try { await signedIn(); return; } catch { /* fall through */ } } await signedOut(); })();
  }, [signedIn, signedOut]);

  if (phase.kind === "loading") return <div className="center"><div className="loading">[System] Connecting…</div></div>;
  if (phase.kind === "signed_out") return <AuthScreen setup={phase.setup} options={phase.options} onDone={signedIn} />;
  if (!phase.me.onboarded) return <><Onboarding me={phase.me} onDone={async () => { setFirstRun(true); await signedIn(); }} /><TellUs screen="onboarding" /></>;

  const logout = async () => { await api("/auth/logout", { method: "POST" }).catch(() => undefined); clearScanDrafts(); await signedOut(); };
  const deleted = async () => { clearScanDrafts(); await signedOut(); };
  return (
    <QuestFlowProvider>
      <InternetCallHost />
      {firstRun && <FirstMission onOpened={() => setFirstRun(false)} />}
      <Shell me={phase.me} logout={logout} deleted={deleted} changed={signedIn} />
    </QuestFlowProvider>
  );
}

function Shell({ me, logout, deleted, changed }: { me: Me; logout: () => Promise<void>; deleted: () => Promise<void>; changed: () => Promise<void> }) {
  const flow = useQuestFlow();
  const status = useStatus();
  const { pathname, hash } = useLocation();
  useEffect(() => { if (!hash) window.scrollTo?.(0, 0); }, [pathname, hash]);
  if (pathname === "/help") return <HelpPage />;
  if (status.data?.lanes_upgrade) return <LanesUpgrade u={status.data.lanes_upgrade} />;
  const link = ([to, label, icon]: (typeof NAV)[number]) => (
    <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => `navbtn ${isActive || (to === "/quests" && UNDER_QUESTS.some((p) => pathname.startsWith(p))) ? "active" : ""}`}>
      <Icon name={icon} /><span>{label}</span>
    </NavLink>);
  const add = <button key="add" type="button" className="navbtn plus" onClick={() => flow.create()} aria-label="Add a quest"><i><Icon name="add" /></i><span>Add</span></button>;
  const nav = [...NAV.slice(0, 3).map(link), add, ...NAV.slice(3).map(link)];
  return (
    <div id="app-shell">
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to the page</a>
      <div className="shell">
        <nav className="rail" aria-label="Main"><div className="sigil"><Sigil /></div>{nav}<span className="spacer" /></nav>
        <main className="main" id="main" tabIndex={-1}>
          <Routes>
            <Route path="/" element={<StatusPage />} />
            <Route path="/practice" element={<PracticePage />} />
            <Route path="/build" element={<QuestBuilderPage />} />
            <Route path="/lanes" element={<LanesPage />} />
            <Route path="/lanes/:key" element={<LanesPage />} />
            <Route path="/attributes" element={<Navigate to="/lanes" replace />} />
            <Route path="/attributes/:key" element={<OldLane />} />
            <Route path="/quests" element={<QuestsPage />} />
            <Route path="/quests/:tab" element={<QuestsPage />} />
            <Route path="/path/:id" element={<PathPage />} />
            <Route path="/scan/:lane" element={<ScanPage playerId={me.id} />} />
            <Route path="/chronicle" element={<ChroniclePage />} />
            <Route path="/chronicle/:tab" element={<ChroniclePage />} />
            <Route path="/player" element={<PlayerPage me={me} onLogout={logout} onChanged={changed} onDeleted={deleted} />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <TellUs />
        </main>
      </div>
      <nav className="tabbar" aria-label="Main">{nav}</nav>
    </div>
  );
}

const RENAMED: Record<string, string> = { career: "work", workout: "body", health: "body" };
/** Links and home-screen shortcuts from before the six lanes keep working. */
function OldLane() {
  const { key = "" } = useParams();
  return <Navigate to={`/lanes/${RENAMED[key] ?? key}`} replace />;
}
