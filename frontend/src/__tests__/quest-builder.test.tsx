import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import QuestBuilder from "../pages/QuestBuilder";
import { MatchPairs } from "../components/games/MatchPairs";
import { Flashcards } from "../components/games/Flashcards";
import { api } from "../api/client";
vi.mock("../api/client", async (orig) => ({ ...(await orig<object>()), api: vi.fn(), issues: () => "Connection interrupted" }));
vi.mock("../components/questSound", () => ({ playQuestSound: vi.fn(), prepareQuestSound: vi.fn() }));
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); vi.useRealTimers(); });

const fixed = (a: string) => [{ question: `${a} one?`, options: ["Alpha", "Beta", "Gamma", "Delta"] }, { question: `${a} two?`, options: ["Up", "Down", "Left", "Right"] }];
const intro = { lanes: ["body", "mind", "money", "relationships", "work", "learning"], max_answers: 5, ai_enabled: true, saved_answers: {}, builds: [],
  styles: [{ key: "mission", label: "Real-world mission", promise: "Do one real thing." }, { key: "battle", label: "Boss battle", promise: "Hit the boss." },
    { key: "match", label: "Match pairs", promise: "Pair fast." }, { key: "flashcards", label: "Flashcards", promise: "Flip." }],
  fixed: { work: fixed("Work"), money: fixed("Money"), relationships: fixed("Rel"), body: fixed("Body"), mind: fixed("Mind"), learning: fixed("Learning") } };
const base = { id: "b1", lane: "work", style: "battle", style_label: "Boss battle", eta_seconds: 40, elapsed_seconds: 5, error: null, feedback: null,
  quest_id: null, xp_awarded: 0, completed: false, answers: [{ q: "Work one?", a: "Beta" }] };
const questions = Array.from({ length: 5 }, (_, i) => ({ prompt: `Round ${i + 1}?`, options: ["Yes", "No"], template: "true_false_v1" }));
function open(path = "/build") {
  render(<MemoryRouter initialEntries={[path]}><QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><QuestBuilder /></QueryClientProvider></MemoryRouter>);
}

it("asks lane, style, two fixed taps, then Strata's follow-up, and sends every answer to the build", async () => {
  vi.mocked(api).mockImplementation(async (path, opts) => {
    if (path === "/quest-builder") return intro;
    if (path === "/quest-builder/next-question") return (opts?.body as { answers: unknown[] }).answers.length === 2
      ? { done: false, question: "Which tool trips you up?", options: ["SQL joins", "Excel pivots", "Python"] } : { done: true };
    if (path === "/quest-builder/builds") return { ...base, status: "building" };
    return { ...base, status: "building" };
  });
  open();
  fireEvent.click(await screen.findByRole("button", { name: "Work & Contribution" }));
  fireEvent.click(screen.getByRole("button", { name: /Boss battle/ }));
  fireEvent.click(await screen.findByRole("button", { name: "Beta" }));
  fireEvent.click(await screen.findByRole("button", { name: "Up" }));
  fireEvent.click(await screen.findByRole("button", { name: "SQL joins" }));
  await waitFor(() => expect(vi.mocked(api).mock.calls.some(([p]) => p === "/quest-builder/builds")).toBe(true));
  const body = vi.mocked(api).mock.calls.find(([p]) => p === "/quest-builder/builds")?.[1]?.body as { lane: string; style: string; answers: unknown[] };
  expect(body).toEqual({ lane: "work", style: "battle", answers: [{ q: "Work one?", a: "Beta" }, { q: "Work two?", a: "Up" },
    { q: "Which tool trips you up?", a: "SQL joins" }] });
});

it("shows the ETA while Strata builds, then the battle, and takes one-tap feedback when it's done", async () => {
  let state: object = { ...base, status: "building" };
  vi.mocked(api).mockImplementation(async (path, opts) => {
    if (path === "/quest-builder/builds/b1/feedback") return state = { ...(state as object), feedback: (opts?.body as { value: string }).value };
    return state;
  });
  open("/build?id=b1");
  expect(await screen.findByText(/About \d+ s left/)).toBeTruthy();
  expect(screen.getByRole("progressbar", { name: "Build progress" })).toBeTruthy();
  state = { ...base, status: "ready", completed: true, xp_awarded: 6, correct: 3,
    plays: questions.map((_, i) => ({ question_index: i, selected_index: 0, correct: i < 3, correct_index: 0, explanation: "x" })),
    quest: { title: "Join the fight", persona: "You are chasing your first data job.", why: "Joins are your gap.", boss: "The Cartesian Golem", questions } };
  await act(async () => { await new Promise((r) => setTimeout(r, 2100)); });
  expect(await screen.findByText("You are chasing your first data job.")).toBeTruthy();
  expect(screen.getByText("+6 practice XP.", { exact: false })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Too easy" }));
  expect(await screen.findByText(/next Work & Contribution quest will adjust/)).toBeTruthy();
});

it("match clears the board pair by pair and flashcards re-queue the cards you missed", () => {
  const done = vi.fn();
  render(<MatchPairs pairs={[{ term: "GET", match: "Read a resource" }, { term: "POST", match: "Create a resource" }]} onDone={done} />);
  fireEvent.click(screen.getByRole("button", { name: "GET" })); fireEvent.click(screen.getByRole("button", { name: "Create a resource" }));
  expect(screen.getByRole("button", { name: "GET" }).className).toContain("is-wrong");
  cleanup();
  const finished = vi.fn();
  render(<Flashcards cards={[{ front: "Q1", back: "A1" }, { front: "Q2", back: "A2" }]} onDone={finished} />);
  fireEvent.click(screen.getByRole("button", { name: "Show answer" })); fireEvent.click(screen.getByRole("button", { name: "Again" }));
  fireEvent.click(screen.getByRole("button", { name: "Show answer" })); fireEvent.click(screen.getByRole("button", { name: "Got it" }));
  fireEvent.click(screen.getByRole("button", { name: "Show answer" })); fireEvent.click(screen.getByRole("button", { name: "Got it" }));
  expect(finished).toHaveBeenCalledWith(1);
});
