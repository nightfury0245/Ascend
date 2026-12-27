import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import type { Quest } from "../api/types";
import { QuestFlowProvider, useQuestFlow } from "../flows/QuestFlow";

const mocks = vi.hoisted(() => ({ complete: vi.fn() }));
vi.mock("../api/hooks", () => ({ useQuestAction: () => ({ mutateAsync: vi.fn() }),
  useComplete: () => ({ mutateAsync: mocks.complete }), useAttribute: () => ({}), useGoals: () => ({}), useAttributes: () => ({}), useQuests: () => ({}), useStatus: () => ({}), useRefreshAll: () => vi.fn() }));
vi.mock("../api/client", () => ({ api: vi.fn(), newKey: () => "request-id", issues: () => "Try again", ApiError: class extends Error {} }));
vi.mock("../api/track", () => ({ trackQuest: vi.fn() }));

const quest = { id: "q1", title: "Rewrite one CV bullet", description: "Rewrite your bullet to explain what you did and its result.",
  completion_criteria: ["One result-focused bullet saved"], expected_outcome: null, attribute: "work", kind: "daily",
  status: "in_progress", estimated_minutes: 5, minimum_minutes: 2, active_seconds: 1, resumed_at: null } as Quest;
function Open() {
  const flow = useQuestFlow();
  return <button onClick={() => flow.focus(quest)}>Open focus</button>;
}
function open() { render(<MemoryRouter><QuestFlowProvider><Open /></QuestFlowProvider></MemoryRouter>); fireEvent.click(screen.getByText("Open focus")); }
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); mocks.complete.mockReset(); });
beforeEach(() => { vi.mocked(api).mockResolvedValue({ action: "continue", steps: [] }); });

describe("quest support", () => {
  it("shows the actual instructions and criteria before the timer", () => {
    open();
    expect(screen.getByText(quest.description!)).toBeTruthy();
    expect(screen.getByText(quest.completion_criteria[0])).toBeTruthy();
    expect(screen.getByRole("timer")).toBeTruthy();
  });
  it("requests task support and says whose time budget it used", async () => {
    vi.mocked(api).mockResolvedValue({ action: "guided_example", minutes: 2, steps: ["Use your CV bullet's actual result."], completion_check: "Bullet saved" });
    open();
    fireEvent.click(screen.getByRole("button", { name: "Show me an example" }));
    expect(await screen.findByText("Use your CV bullet's actual result.")).toBeTruthy();
    expect(api).toHaveBeenCalledWith("/quests/q1/support", expect.objectContaining({ body: { trigger: "stuck", available_minutes: 5, budget_source: "quest_estimate" } }));
    fireEvent.change(screen.getByLabelText("Minutes you have now"), { target: { value: "0" } });
    fireEvent.click(screen.getByRole("button", { name: "Fit it to this time" }));
    await waitFor(() => expect(api).toHaveBeenLastCalledWith("/quests/q1/support", expect.objectContaining({ body: { trigger: "entry", available_minutes: 0, budget_source: "user_input" } })));
  });
  it("does not report untouched rating defaults as explicit feedback", async () => {
    mocks.complete.mockRejectedValue(new Error("Stop after capture"));
    open();
    fireEvent.click(screen.getByRole("button", { name: "Finish" }));
    expect(screen.queryByText(/not cleared/i)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Record result" }));
    await waitFor(() => expect(mocks.complete).toHaveBeenCalledWith(expect.objectContaining({ body: expect.objectContaining({ feel_explicit: false, engagement_explicit: false, blockers: [] }) })));
  });
});
