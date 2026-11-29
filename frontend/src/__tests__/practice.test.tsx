import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Practice, { DailyPracticeCard } from "../pages/Practice";
import { api } from "../api/client";
vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Connection interrupted" }));
vi.mock("../components/questSound", () => ({ playQuestSound: vi.fn(), prepareQuestSound: vi.fn() }));
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); });
const questions = Array.from({ length: 5 }, (_, i) => ({ id: `python:${i}`, template: "mcq_v1", prompt: `Concept ${i+1}`, options: ["First", "Second"] }));
const session = { id: "s", topic: "Python", source: "bank", questions, answers: [], completed: false, correct: 0, xp_awarded: 0, context_title: "Python goal" };
function open(path = "/practice") { render(<MemoryRouter initialEntries={[path]}><QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><Practice /></QueryClientProvider></MemoryRouter>); }
it("offers instant and generated challenges and locks each answer behind server feedback", async () => {
  vi.mocked(api).mockImplementation(async (path) => path === "/practice" ? { session: null, recommended_topic: "python", context_title: "Python goal", topics: [{ key: "python", label: "Python" }] }
    : path === "/practice/sessions" ? session : { ...session, answers: [{ selected_index: 0, correct_index: 1, correct: false, explanation: "Second is correct." }] });
  open();
  expect(await screen.findByRole("button", { name: "Generate challenge" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Play daily five" }));
  await screen.findByText("Concept 1");
  expect((screen.getByRole("button", { name: "Check answer" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "First" }));
  fireEvent.click(screen.getByRole("button", { name: "Check answer" }));
  expect(await screen.findByText("Second is correct.")).toBeTruthy();
  expect(vi.mocked(api).mock.calls.at(-1)?.[1]?.body).toEqual({ question_index: 0, selected_index: 0 });
  fireEvent.click(screen.getByRole("button", { name: "Next question" }));
  expect(screen.getByText("Concept 2")).toBeTruthy();
});
it("resumes persisted progress without making another session", async () => {
  vi.mocked(api).mockResolvedValue({ session: { ...session, answers: [{ selected_index: 0, correct_index: 1, correct: false, explanation: "Learn this" }] } });
  open(); await screen.findByText("Concept 2");
  await waitFor(() => expect(vi.mocked(api).mock.calls.every(([, opts]) => !opts?.method)).toBe(true));
});

it("starts directly after the explicit Home action without another questionnaire", async () => {
  vi.mocked(api).mockImplementation(async path => path === "/practice" ? { session: null, recommended_topic: "python", context_title: "Python goal", topics: [] } : session);
  open("/practice?start=bank"); await screen.findByText("Concept 1");
  expect(vi.mocked(api).mock.calls.filter(([path, opts]) => path === "/practice/sessions" && opts?.method === "POST")).toHaveLength(1);
});

it.each([false, true])("Home reflects saved progress and completion instead of offering a reroll (%s)", async completed => {
  vi.mocked(api).mockResolvedValue({ session: { ...session, completed, correct: completed ? 4 : 1, xp_awarded: completed ? 8 : 0,
    answers: [{ correct: true }, { correct: false }] } });
  render(<MemoryRouter><QueryClientProvider client={new QueryClient()}><DailyPracticeCard /></QueryClientProvider></MemoryRouter>);
  expect(await screen.findByRole("link", { name: completed ? "Review today's five" : "Continue today's five" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Play daily five" })).toBeNull();
  expect(vi.mocked(api).mock.calls.every(([, opts]) => !opts?.method)).toBe(true);
});

it("updates the shared Home cache immediately after starting, even while the overview is fresh", async () => {
  vi.mocked(api).mockImplementation(async path => path === "/practice" ? { session: null, recommended_topic: "python", context_title: "Python goal", topics: [] } : session);
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: 60_000 } } });
  render(<MemoryRouter><QueryClientProvider client={client}><Routes>
    <Route path="/" element={<DailyPracticeCard />} /><Route path="/practice" element={<Practice />} />
  </Routes></QueryClientProvider></MemoryRouter>);
  fireEvent.click(await screen.findByRole("link", { name: "Play daily five" }));
  await screen.findByText("Concept 1");
  fireEvent.click(screen.getByRole("link", { name: "Back to my day" }));
  expect(await screen.findByRole("link", { name: "Continue today's five" })).toBeTruthy();
  expect(vi.mocked(api).mock.calls.filter(([path, opts]) => path === "/practice/sessions" && opts?.method === "POST")).toHaveLength(1);
});
