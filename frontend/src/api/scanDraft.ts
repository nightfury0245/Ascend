/* Account-scoped offline recovery. Device copies are cleared on sign-out; files and medical data aren't cached. */
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api } from "./client";
import { STORAGE_PREFIX, storageKey } from "./deployment";

export type SaveState = "loading" | "saved" | "saving" | "offline" | "conflict" | "error";
export type Draft = Record<string, unknown>;
export interface ScanView {
  lane: "work" | "body"; status: "new" | "draft" | "completed" | "skipped"; revision: number; data: Draft;
  missing: string[]; capacity: { weekday_minutes: number }; proposal: Route | null;
  accepted: { goal_id: string; quest_ids: string[]; candidates: { lane: string; goal_id: string }[] } | null;
  cv?: { filename: string; skills: string[]; added_at: string } | null;   // Work: the CV's derived skill list only
  ai_enabled?: boolean;
}
export interface RouteQuest { title: string; minutes: number; minimum_minutes: number; description: string; criteria: string[] }
export interface Route {
  id: string; lane: string; source: "rules" | "ai"; summary: string; steps: Record<string, string>;
  goal: { title: string; milestones: string[]; specialisations: string[] }; quests: RouteQuest[];
  assumptions: string[]; unknowns: string[]; money_candidate: { title: string; reason: string } | null;
  health_candidate: { title: string; reason: string } | null; safety_note?: string;
  draft_revision?: number; fallback_reason?: "ai_unavailable" | "ai_off";
}

const key = (lane: string) => storageKey(`ps_scan_v3_${lane}`);
export function clearScanDrafts() {
  try { Object.keys(localStorage).filter((k) => k.startsWith(STORAGE_PREFIX) && /^ps_scan_v[123]_/.test(k.slice(STORAGE_PREFIX.length))).forEach((k) => localStorage.removeItem(k)); } catch { /* storage blocked */ }
}
export function clearLegacyScanDrafts() {
  try { Object.keys(localStorage).filter((k) => k.startsWith(STORAGE_PREFIX) && /^ps_scan_v[12]_/.test(k.slice(STORAGE_PREFIX.length))).forEach((k) => localStorage.removeItem(k)); } catch { /* storage blocked */ }
}
const BEFORE: [string, string][] = [["_work", "_career"], ["_body", "_workout"]];     // a draft cached before the six lanes is read once, then re-keyed
const readLocal = (lane: string): { base: number; data: Draft; dirty: boolean } | null => {
  try {
    const now = window.localStorage.getItem(key(lane)), [to, from] = BEFORE.find(([x]) => lane.endsWith(x)) ?? ["", ""];
    if (now || !to) return now ? JSON.parse(now) : null;
    const old = key(lane.slice(0, -to.length) + from), v = window.localStorage.getItem(old);
    if (v) { window.localStorage.setItem(key(lane), v); window.localStorage.removeItem(old); }
    return v ? JSON.parse(v) : null;
  } catch { return null; }
};
const writeLocal = (lane: string, v: { base: number; data: Draft; dirty: boolean } | null) => {
  try { if (v) window.localStorage.setItem(key(lane), JSON.stringify(v)); else window.localStorage.removeItem(key(lane)); } catch { /* storage blocked */ }
};

export function useScanDraft(lane: string, playerId?: string) {
  const cache = playerId ? `${playerId}_${lane}` : "";
  const [view, setView] = useState<ScanView | null>(null);
  const [data, setData] = useState<Draft>({});
  const [state, setState] = useState<SaveState>("loading");
  const [theirs, setTheirs] = useState<Draft | null>(null);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const rev = useRef(0);
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const latest = useRef<Draft>({});
  const dirty = useRef(false);
  const queue = useRef<Promise<void>>(Promise.resolve());
  const conflict = useRef(false);
  const active = useRef(true);

  const push = useCallback((d: Draft) => {
    const pending = queue.current.then(async () => {
    if (!active.current) return;
    if (conflict.current) throw new ApiError(409, "draft_conflict", "Resolve the scan conflict before continuing.");
    setState("saving");
    try {
      const v = await api<ScanView>(`/scans/${lane}`, { method: "PUT", body: { revision: rev.current, data: d } });
      rev.current = v.revision;
      setView(v);
      if (latest.current === d) { dirty.current = false; if (cache) writeLocal(cache, null); setState("saved"); }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) { conflict.current = true; setTheirs((e.details.data as Draft) ?? {}); rev.current = Number(e.details.revision); setState("conflict"); }
      else setState(e instanceof ApiError && e.status === 0 ? "offline" : "error");
      throw e;
    }
    });
    queue.current = pending.catch(() => undefined);
    return pending;
  }, [lane, cache]);

  useEffect(() => {
    let live = true;
    active.current = true;
    api<ScanView>(`/scans/${lane}`).then((v) => {
      if (!live) return;
      setView(v);
      rev.current = v.revision;
      const local = cache ? readLocal(cache) : null;
      if (local?.dirty && JSON.stringify(local.data) !== JSON.stringify(v.data)) {
        latest.current = local.data;
        dirty.current = true;
        setData(local.data);
        if (local.base === v.revision) void push(local.data).catch(() => undefined);
        else { conflict.current = true; setTheirs(v.data); setState("conflict"); }
      } else { latest.current = v.data; setData(v.data); setState("saved"); }
    }).catch(() => {
      const local = cache ? readLocal(cache) : null;
      if (local) { latest.current = local.data; dirty.current = local.dirty; setData(local.data); rev.current = local.base; }
      setState("offline");
    });
    return () => { live = false; active.current = false; clearTimeout(timer.current); };
  }, [lane, cache, push, loadAttempt]);

  useEffect(() => {
    const retry = () => {
      if (state !== "offline" && state !== "error") return;
      if (!view) setLoadAttempt((a) => a + 1);
      else if (dirty.current) void push(latest.current).catch(() => undefined);
    };
    window.addEventListener("online", retry);
    return () => window.removeEventListener("online", retry);
  }, [state, push, view]);

  const update = useCallback((patch: Draft) => {
    const d = { ...latest.current, ...patch };
    latest.current = d;
    dirty.current = true;
    setData(d);
    if (cache) writeLocal(cache, { base: rev.current, data: d, dirty: true });
    if (state === "conflict") return;      // never overwrite while the player is choosing
    clearTimeout(timer.current);
    timer.current = setTimeout(() => void push(d).catch(() => undefined), 500);
  }, [cache, push, state]);

  const resolve = useCallback((keep: "mine" | "theirs") => {
    const d = keep === "mine" ? latest.current : (theirs ?? {});
    latest.current = d;
    setData(d);
    setTheirs(null);
    conflict.current = false;
    if (keep === "theirs") { dirty.current = false; if (cache) writeLocal(cache, null); setState("saved"); } else void push(d).catch(() => undefined);
  }, [cache, push, theirs]);

  /** Save now if anything is unsaved (before drafting a route or leaving). */
  const flush = useCallback(async () => {
    clearTimeout(timer.current);
    if (conflict.current) throw new ApiError(409, "draft_conflict", "Resolve the scan conflict before continuing.");
    if (dirty.current) await push(latest.current);
  }, [push]);

  return { view, setView, data, update, state, theirs, resolve, flush, retry: () => setLoadAttempt((a) => a + 1) };
}

export const SAVE_LABEL: Record<SaveState, string> = {
  loading: "Loading…", saved: "Saved", saving: "Saving…", offline: "Offline: saved on this device",
  conflict: "Conflict: review changes", error: "Could not save",
};
