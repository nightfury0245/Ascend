import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api, refreshSession, setAccessToken, setSignedOutHandler } from "./api/client";
import { clearLegacyScanDrafts, clearScanDrafts } from "./api/scanDraft";
import type { Me } from "./api/types";
import { Icon, Sigil } from "./components/ui";
import { QuestFlowProvider } from "./flows/QuestFlow";
import AttributesPage from "./pages/Attributes";
import AuthScreen from "./pages/Auth";
import ChroniclePage from "./pages/Chronicle";
import Onboarding from "./pages/Onboarding";
import PlayerPage from "./pages/Player";
import QuestsPage from "./pages/Quests";
import ScanPage from "./pages/Scan";
import StatusPage from "./pages/Status";
import PracticePage from "./pages/Practice";
import QuestBuilderPage from "./pages/QuestBuilder";
import InternetCallHost from "./components/InternetCallHost";

type Phase = { kind: "loading" } | { kind: "signed_out"; setup: boolean; registrationOpen: boolean } | { kind: "in"; me: Me };

const NAV: [string, string][] = [["/", "Status"], ["/attributes", "Attributes"], ["/quests", "Quests"], ["/chronicle", "Chronicle"], ["/player", "Player"]];
const ICON_FOR: Record<string, string> = { "/": "status", "/attributes": "attributes", "/quests": "quests", "/chronicle": "chronicle", "/player": "player" };

export default function App() {
  const [phase, setPhase] = useState<Phase>({ kind: "loading" });
  const qc = useQueryClient();

  const signedOut = useCallback(async () => {
    setAccessToken(null);
    qc.clear();
    const s = await api<{ setup_required: boolean; registration_open: boolean }>("/auth/status", { auth: false }).catch(() => ({ setup_required: false, registration_open: false }));
    setPhase({ kind: "signed_out", setup: s.setup_required, registrationOpen: s.registration_open });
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
  if (phase.kind === "signed_out") return <AuthScreen setup={phase.setup} registrationOpen={phase.registrationOpen} onDone={signedIn} />;
  if (!phase.me.onboarded) return <Onboarding me={phase.me} onDone={signedIn} />;

  const logout = async () => { await api("/auth/logout", { method: "POST" }).catch(() => undefined); clearScanDrafts(); await signedOut(); };
  const deleted = async () => { clearScanDrafts(); await signedOut(); };
  const nav = NAV.map(([to, label]) => (
    <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => `navbtn ${isActive ? "active" : ""}`}>
      <Icon name={ICON_FOR[to]} /><span>{label}</span>
    </NavLink>
  ));
  return (
    <QuestFlowProvider>
      <InternetCallHost />
      <div className="shell">
        <nav className="rail" aria-label="Main"><div className="sigil"><Sigil /></div>{nav}<span className="spacer" /></nav>
        <main className="main" id="main">
          <Routes>
            <Route path="/" element={<StatusPage />} />
            <Route path="/practice" element={<PracticePage />} />
            <Route path="/build" element={<QuestBuilderPage />} />
            <Route path="/attributes" element={<AttributesPage />} />
            <Route path="/attributes/:key" element={<AttributesPage />} />
            <Route path="/quests" element={<QuestsPage />} />
            <Route path="/quests/:tab" element={<QuestsPage />} />
            <Route path="/scan/:lane" element={<ScanPage playerId={phase.me.id} />} />
            <Route path="/chronicle" element={<ChroniclePage />} />
            <Route path="/chronicle/:tab" element={<ChroniclePage />} />
            <Route path="/player" element={<PlayerPage me={phase.me} onLogout={logout} onChanged={signedIn} onDeleted={deleted} />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
      <nav className="tabbar" aria-label="Main">{nav}</nav>
    </QuestFlowProvider>
  );
}
