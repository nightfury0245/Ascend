import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import type { PlanItem, Quest, Status } from "../api/types";
import StatusPage, { nextUp } from "../pages/Status";

let status: Status;
vi.mock("../api/hooks", () => ({ useStatus: () => ({ data: status }), useRefreshAll: () => vi.fn() }));
vi.mock("../api/client", () => ({ api: vi.fn().mockResolvedValue({}), issues: () => "Request failed.", newKey: () => crypto.randomUUID() }));
vi.mock("../flows/QuestFlow", () => ({ useQuestFlow: () => ({ create: vi.fn() }), Dia: () => null, kindLabel: () => "Daily quest" }));

const quest = (id: string, over: Partial<Quest> = {}) => ({ id, title: id, attribute: "body", status: "planned", estimated_minutes: 20, kind: "daily", shaped: null, ...over }) as Quest;
const item = (q: Quest, over: Partial<PlanItem> = {}) => ({ id: "i" + q.id, role: "core", start_at: "2026-12-24T10:00:00Z", minutes: q.estimated_minutes, timed: false, quest: q, ...over }) as PlanItem;
const base = (over: Partial<Status> = {}): Status => ({
  player: { name: "Asha", title: "First Step", level: 1, rank: "E", xp: { level: 1, total: 0, into_level: 0, for_next: 100 }, next_rank: { rank: null, requirements: [] } },
  north_star: null, radar: [], emblem: { stage: 1 }, days_shown_up: 1, attributes: [], active_quests: [], recent_achievements: [], system_messages: [], next_unlock: null, recent_changes: [], scans: [],
  planning_notice: false, break: null, welcome_back: null, tomorrow_ready: false, lanes_upgrade: null, lane_suggestions: [], spotlight_question: null, path: null, north_star_drafts: [], activation: null,
  today: { id: "t", date: "2026-12-24", mode: "normal", budget_minutes: 30, focus_minutes_planned: 0, notes: [], deferred: [], items: [], week: [], daily_clear: false, version: 1, generated_at: "", recovery_until: null }, ...over });
const show = () => render(<MemoryRouter><QueryClientProvider client={new QueryClient()}><StatusPage /></QueryClientProvider></MemoryRouter>);
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("puts one next step on top, and says nothing about what is missing", () => {
  vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: true })));
  const today = base().today;
  status = base({ today: { ...today, items: [item(quest("Walk")), item(quest("Call home"))] } });
  const { container } = show();
  expect(screen.getByRole("heading", { name: "Do this next" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Walk" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Later today" })).toBeTruthy();
  expect(screen.getByText("Taking shape from what you do")).toBeTruthy();
  expect(container.textContent).not.toMatch(/missed|overdue|streak|quiet|behind|deferred|remaining/i);
});

it("offers the way back only right after something enjoyed, never first", () => {
  const today = base().today, shaped = quest("Open the update", { shaped: { after: "Guitar", why: "" } });
  expect(nextUp(base({ today: { ...today, items: [item(shaped), item(quest("Guitar"))] } }))!.q.id).toBe("Guitar");
  expect(nextUp(base({ today: { ...today, items: [item(shaped), item(quest("Guitar", { status: "done" })), item(quest("Read"))] } }))!.q.id).toBe("Open the update");
  expect(nextUp(base({ today: { ...today, week: [quest("Stretch")] } }))).toMatchObject({ kind: "today" });
  expect(nextUp(base())).toBeNull();
});

it("leads a new Player who chose Work to its short scan", () => {
  vi.stubGlobal("matchMedia", vi.fn(() => ({ matches: true })));
  const scan = { lane: "work", status: "new", focus: true, title: "Work & Contribution scan", promise: "" } as const;
  status = base({ activation: { stage: "initialized", journey_version: "act1-v1", lane_note: "", focus_lanes: ["work"], scan, mission: null, alternatives: [], quest: null, next_mission: null, next_note: "" } });
  show();
  expect(screen.getByRole("heading", { name: "Work & Contribution scan" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Open" })).toBeTruthy();
});
