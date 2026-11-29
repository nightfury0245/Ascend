import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { QuestStartPlan } from "../components/QuestStartPlan";

vi.mock("../api/client", () => ({ api: vi.fn(), newKey: () => "plan-key", issues: () => "This plan changed. Reload before saving." }));
const initial = { eligible: true, plan: null, suggestion: { quest_hash: "hash", first_step: "Open your CV draft.",
  cues: [{ key: "open_quest", text: "I open this quest" }, { key: "after_breakfast", text: "I finish breakfast" }] } };
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); });
async function open(saved = false) {
  render(<QuestStartPlan questId="q1" />);
  expect(api).not.toHaveBeenCalled();
  const details = screen.getByText(/Plan my next start/).closest("details")!;
  details.open = true; fireEvent(details, new Event("toggle"));
  if (saved) await screen.findByText("Saved start plan");
  else await screen.findByRole("button", { name: "I finish breakfast" });
}

describe("optional start plan", () => {
  it("loads only when opened and saves a chosen cue without requesting a start or reward", async () => {
    const saved = { ...initial, plan: { revision: "r1", cue_key: "after_breakfast", cue_text: "I finish breakfast",
      first_step: initial.suggestion.first_step, stale: false, rehearsed_at: null } };
    vi.mocked(api).mockResolvedValueOnce(initial).mockResolvedValueOnce(saved);
    await open();
    fireEvent.click(screen.getByRole("button", { name: "I finish breakfast" }));
    fireEvent.click(screen.getByRole("button", { name: "Save start plan" }));
    await screen.findByText("Saved start plan");
    expect(api).toHaveBeenLastCalledWith("/quests/q1/action-plan", expect.objectContaining({ method: "PUT", body: {
      revision: null, quest_hash: "hash", cue_key: "after_breakfast", cue_text: "", rehearsed: false } }));
    expect(screen.getByText(/Saving or picturing a plan earns no XP/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "I've pictured this start" })).toBeTruthy();
  });
  it("keeps typed cue on a failed save and offers an explicit reload", async () => {
    vi.mocked(api).mockResolvedValueOnce(initial).mockRejectedValueOnce(new Error("conflict"));
    await open();
    fireEvent.click(screen.getByRole("button", { name: "My own cue" }));
    const input = screen.getByLabelText("My start cue");
    fireEvent.change(input, { target: { value: "I close my meeting" } });
    fireEvent.click(screen.getByRole("button", { name: "Save start plan" }));
    await screen.findByRole("alert");
    expect((input as HTMLInputElement).value).toBe("I close my meeting");
    expect(screen.getByRole("button", { name: "Reload saved plan" })).toBeTruthy();
  });
  it("removes a saved plan using its revision and never auto-rehearses it", async () => {
    vi.mocked(api).mockResolvedValueOnce({ ...initial, plan: { revision: "r1", cue_key: "open_quest", cue_text: "I open this quest",
      first_step: initial.suggestion.first_step, stale: false, rehearsed_at: null } }).mockResolvedValueOnce(initial);
    await open(true);
    expect(screen.queryByRole("button", { name: "I finish breakfast" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Edit plan" }));
    expect(screen.getByRole("button", { name: "I finish breakfast" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Remove plan" }));
    await waitFor(() => expect(api).toHaveBeenLastCalledWith("/quests/q1/action-plan?revision=r1", { method: "DELETE" }));
  });
});
