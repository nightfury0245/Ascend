import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import type { Status } from "../api/types";
import StatusPage from "../pages/Status";

vi.mock("../api/hooks", () => ({ useStatus: () => ({ data: status }), useRefreshAll: () => vi.fn() }));
vi.mock("../api/client", () => ({ api: vi.fn().mockResolvedValue({}), issues: () => "Request failed.", newKey: () => crypto.randomUUID() }));
vi.mock("../flows/QuestFlow", () => ({ useQuestFlow: () => ({ create: vi.fn() }) }));

const scan = { lane: "career", status: "new", focus: true, title: "Scan your Career", promise: "Unlock a focused route and a first useful mission." } as const;
const status: Status = {
  player: { name: "New Player", title: "Newly awakened", level: 1, rank: "E", xp: { level: 1, total: 0, into_level: 0, for_next: 100 }, next_rank: { rank: null, requirements: [] } },
  north_star: null, radar: [], attributes: [], active_quests: [], recent_achievements: [], system_messages: [],
  next_unlock: null, recent_changes: [], scans: [scan], planning_notice: false,
  streak: { current: 0, longest: 0, today: false, repair: null }, break: null, welcome_back: null, tomorrow_ready: false,
  today: { id: "today", date: "2026-11-13", mode: "normal", budget_minutes: 30, focus_minutes_planned: 0, notes: [], deferred: [], items: [], daily_clear: false, version: 1, generated_at: "", recovery_until: null },
  activation: { stage: "initialized", journey_version: "act1-v1", lane_note: "Zero means no evidence yet.", focus_lanes: ["career"], scan,
    mission: null, alternatives: [], quest: null, next_mission: null, next_note: "Your first mission unlocks Level 2." },
};

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("leads a new player's home with their radar and one scan action, without an empty Today panel", () => {
  vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: true })));
  render(<MemoryRouter><QueryClientProvider client={new QueryClient()}><StatusPage /></QueryClientProvider></MemoryRouter>);
  const player = screen.getByRole("heading", { name: "Player" });
  expect(screen.queryByRole("heading", { name: "Today" })).toBeNull();
  const card = screen.getByRole("button", { name: /Scan your Career/ });
  expect(card.closest("section")?.contains(player)).toBe(true);
  expect(screen.queryByRole("button", { name: "Start this mission" })).toBeNull();
});
