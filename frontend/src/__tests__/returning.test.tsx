import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { TakeBreak, TomorrowCard } from "../components/Returning";

vi.mock("../api/hooks", () => ({ useRefreshAll: () => vi.fn() }));
vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed.", newKey: () => "k" }));
vi.mock("../flows/QuestFlow", () => ({ useQuestFlow: () => ({ create: vi.fn() }) }));
afterEach(() => { cleanup(); vi.clearAllMocks(); });

it("swaps and keeps tomorrow's first step", async () => {
  const o = (ref: string, title: string) => ({ ref, title, attribute: "body", minutes: 10, start_at: null });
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
  const { container } = render(<TakeBreak current={null} />);
  expect(container.textContent).not.toMatch(/streak|lose|lost/i);
  fireEvent.change(screen.getByLabelText("Break length"), { target: { value: "" } });
  fireEvent.click(screen.getByRole("button", { name: "Take a break" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/break", { method: "PUT", body: { days: null } }));
});
