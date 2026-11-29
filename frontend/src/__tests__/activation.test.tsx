import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { Activation, Mission, Quest, ScanCta } from "../api/types";
import { ActivationRail } from "../components/ActivationRail";

vi.mock("../api/client", () => ({ api: vi.fn().mockResolvedValue({ stage: "x" }), issues: () => "Request failed.", newKey: () => crypto.randomUUID() }));

const mission = (lane: Mission["lane"], title: string): Mission => ({
  lane, lane_name: lane[0].toUpperCase() + lane.slice(1), title, description: "Do the thing.", why: "A real baseline.", minutes: 5,
  minimum_minutes: 2, completion: "Done", criteria: ["Written down"], fallback: "Smaller step: look only.",
});
const act: Activation = {
  stage: "initialized", journey_version: "act1-v1", lane_note: "Zero means no evidence yet.", focus_lanes: ["money"], scan: null,
  mission: mission("money", "Write one money number"), alternatives: [mission("workout", "Five easy minutes of movement")],
  quest: null, next_mission: mission("workout", "Five easy minutes of movement"), next_note: "Then you choose.",
};
const careerScan: ScanCta = { lane: "career", status: "new", focus: true, title: "Scan your Career", promise: "Unlock a focused route and a first useful mission." };
const wrap = (a: Activation, nextScan: ScanCta | null = null) => render(
  <QueryClientProvider client={new QueryClient()}><MemoryRouter><ActivationRail a={a} nextScan={nextScan} /></MemoryRouter></QueryClientProvider>);
const done = (over: Partial<Quest>): Quest => ({
  id: "q1", kind: "daily", is_trial: false, title: "Write one money number", description: null, expected_outcome: null, completion_criteria: [],
  attribute: "money", skill_id: null, skill_name: null, goal_id: null, goal_title: null, milestone_id: null, difficulty: 1, estimated_minutes: 5,
  minimum_minutes: 2, priority: "normal", status: "done", outcome: "cleared", scheduled_date: null, original_date: null, reschedule_count: 0,
  deadline: null, host_category: null, source: "system", xp_awarded: 15, ...over } as Quest);

afterEach(() => { cleanup(); vi.mocked(api).mockClear(); });

describe("ActivationRail", () => {
  it("shows one primary action with lane, time, completion, fallback and next before starting", () => {
    wrap(act);
    expect(screen.getByRole("heading", { name: "Write one money number" })).toBeTruthy();
    for (const label of ["Why now", "Time", "Counts when", "Too much today?", "Next"]) expect(screen.getByText(label)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Start this mission" })).toBeTruthy();
    expect(screen.getByText(/Money lane · your focus/)).toBeTruthy();
  });

  it("records only named events: landing and primary CTA impression", async () => {
    wrap(act);
    await waitFor(() => expect(vi.mocked(api).mock.calls.length).toBeGreaterThanOrEqual(2));
    const names = vi.mocked(api).mock.calls.map(([, o]) => (o?.body as { event_name: string }).event_name);
    expect(names).toEqual(expect.arrayContaining(["activation.landing_viewed", "activation.primary_cta_impressed"]));
    for (const [, o] of vi.mocked(api).mock.calls) expect(Object.keys(o?.body as object).sort()).not.toContain("text");
  });

  it("lets the player swap to a safe alternative or leave without a penalty", () => {
    wrap(act);
    fireEvent.click(screen.getByRole("button", { name: "Choose a different first step" }));
    fireEvent.click(screen.getByRole("button", { name: /Five easy minutes of movement/ }));
    expect(screen.getByRole("heading", { name: "Five easy minutes of movement" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Skip the tour" }));
    expect(screen.getByText(/progress stay/)).toBeTruthy();
  });

  it("leads a Career focus with one Scan your Career card, not a setup quest or a timer", () => {
    wrap({ ...act, focus_lanes: ["career"], scan: careerScan });
    const card = screen.getByRole("button", { name: /Scan your Career/ });
    expect(card.textContent).toContain("Unlock a focused route and a first useful mission.");
    expect(screen.queryByRole("button", { name: "Start this mission" })).toBeNull();
    expect(screen.queryByText(/Name your next skill/)).toBeNull();
    fireEvent.click(card);
    const sent = vi.mocked(api).mock.calls.map(([p, o]) => [p, (o?.body as { event_name?: string })?.event_name]);
    expect(sent).toContainEqual(["/interactions", "setup.scan_opened"]);
    expect(sent.some(([p]) => String(p).includes("/start") || p === "/activation/mission")).toBe(false);
  });

  it("puts one scan card in the receipt instead of two plain links", () => {
    wrap({ ...act, stage: "receipt_seen", quest: done({}) }, careerScan);
    expect(screen.getAllByRole("button", { name: /Scan your/ })).toHaveLength(1);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
    expect(screen.getByText(/\+15 XP/)).toBeTruthy();
  });

  it("leaves the scan CTA on the radar home when that owns the entry point", () => {
    render(<QueryClientProvider client={new QueryClient()}><MemoryRouter>
      <ActivationRail a={{ ...act, scan: careerScan }} scanOnHome />
    </MemoryRouter></QueryClientProvider>);
    expect(screen.queryByRole("button", { name: /Scan your Career/ })).toBeNull();
    expect(screen.queryByRole("button", { name: "Start this mission" })).toBeNull();
  });

  it("is honest about a not-cleared quest and about a corrected award", () => {
    wrap({ ...act, stage: "receipt_seen", quest: done({ outcome: "not_cleared", xp_awarded: 0 }) });
    expect(screen.getByText(/No XP/)).toBeTruthy();
    expect(screen.queryByText(/first real evidence/)).toBeNull();
    cleanup();
    wrap({ ...act, stage: "receipt_seen", quest: done({ title: "Name your next skill", attribute: "career", outcome: "not_cleared", xp_awarded: 10,
      xp_correction: { amount: -10, reason: "Correction: a setup step was rewarded in error" } }) });
    expect(screen.getByText(/rewarded in error/).textContent).toMatch(/no longer counts toward your level/);
    expect(screen.queryByText(/Act I cleared/)).toBeNull();
  });
});
