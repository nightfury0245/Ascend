import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { StreakLine, TakeBreak, TomorrowCard } from "../components/Returning";

vi.mock("../api/hooks", () => ({ useRefreshAll: () => vi.fn() }));
vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed.", newKey: () => "k" }));
vi.mock("../flows/QuestFlow", () => ({ useQuestFlow: () => ({ create: vi.fn() }) }));
afterEach(() => { cleanup(); vi.clearAllMocks(); });

it("never shows a zero or a lost streak", () => {
  const line = (current: number, longest: number, repair: number | null = null) => {
    const { container, unmount } = render(<StreakLine s={{ current, longest, repair, today: false }} />);
    const text = container.textContent; unmount(); return text;
  };
  expect(line(0, 9)).toBe("");
  expect(line(0, 9, 9)).toBe("Life happens. One small quest today keeps your 9 days.");
  expect(line(1, 9)).toBe("Start again: 1 day");
  expect(line(1, 1)).toContain("1 day showing up");
  expect(line(12, 12)).toContain("12 days showing up");
});

it("swaps and keeps tomorrow's first step", async () => {
  const o = (ref: string, title: string) => ({ ref, title, attribute: "health", minutes: 10, start_at: null });
  vi.mocked(api).mockResolvedValue({ date: "2026-12-09", kept: false, options: [o("a", "Walk"), o("b", "Stretch")] });
  render(<QueryClientProvider client={new QueryClient()}><TomorrowCard /></QueryClientProvider>);
  await screen.findByText("Walk");
  fireEvent.click(screen.getByRole("button", { name: "Swap" }));
  screen.getByText("Stretch");
  fireEvent.click(screen.getByRole("button", { name: "Keep" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/plan/tomorrow", { method: "PUT", body: { ref: "b" } }));
});

it("starts an open-ended break", async () => {
  vi.mocked(api).mockResolvedValue(undefined);
  render(<TakeBreak current={null} />);
  fireEvent.change(screen.getByLabelText("Break length"), { target: { value: "" } });
  fireEvent.click(screen.getByRole("button", { name: "Take a break" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/break", { method: "PUT", body: { days: null } }));
});
