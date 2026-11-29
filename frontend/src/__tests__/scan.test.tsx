import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../api/client";
import ScanPage from "../pages/Scan";

vi.mock("../api/client", () => {
  class ApiError extends Error {
    status: number; code: string; details: Record<string, unknown>;
    constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) { super(message); this.status = status; this.code = code; this.details = details; }
  }
  return { ApiError, api: vi.fn(), issues: () => "Request failed.", newKey: () => "test-key" };
});

const OUTCOMES = [["interview", "Prepare for interviews"], ["learn_skill", "Learn a skill"], ["portfolio", "Build a portfolio"], ["job_search", "Find / switch a job"]];
const CAT = {
  version: "scan-v2",
  career: { outcomes: OUTCOMES.map(([key, label]) => ({ key, label })),
            clusters: [{ key: "build", label: "Build software", paths: [{ key: "backend", label: "Backend", chips: ["Python", "APIs"] }] }] },
  workout: { sports: ["badminton", "running", "cricket", "swimming"].map((k) => ({ key: k, label: k })), max_sports: 3,
             goals: [{ key: "strength", label: "Get stronger" }], starts: [{ key: "beginner", label: "Complete beginner" }],
             environments: [], equipment: [], windows: [], health_scopes: [] },
};
const VIEW = (lane: string, data = {}, revision = 0) => ({ lane, status: "new", revision, data, missing: [], capacity: { weekday_minutes: 60 },
  proposal: null, accepted: null, cv: null, ai_enabled: true });
const ROUTE = { id: "r1", lane: "career", source: "rules", fallback_reason: "ai_unavailable", summary: "Find / switch a job. Your first real action: rewrite one CV bullet.",
  steps: { current_evidence: "", next_capability: "", first_proof: "", first_mission: "Rewrite one CV bullet" },
  goal: { title: "Find / switch a job", milestones: ["A CV with result-focused bullets"], specialisations: [] },
  quests: [{ title: "Rewrite one CV bullet", minutes: 10, minimum_minutes: 5, description: "", criteria: ["One bullet rewritten"] }],
  assumptions: [], unknowns: [], money_candidate: null, health_candidate: null };

function mockServer(saved: { body?: unknown }[], putError?: unknown, routeGate?: Promise<void>) {
  vi.mocked(api).mockImplementation(async (path: string, opts?: { method?: string; body?: unknown }) => {
    if (path === "/scans/catalogue") return CAT;
    if (path === "/scans/career/cv" && opts?.method === "POST") return { ...VIEW("career"), cv: { filename: "resume.txt", skills: ["Python"], added_at: "2026-11-15" } };
    if (path.endsWith("/route") || path.endsWith("/route/stream")) { await routeGate; return ROUTE; }
    if (opts?.method === "PUT") { saved.push({ body: opts.body }); if (putError) throw putError; return VIEW(path.split("/")[2], (opts.body as { data: object }).data, 1); }
    return VIEW(path.split("/")[2]);
  });
}
const open = (lane: string) => render(
  <QueryClientProvider client={new QueryClient()}>
    <MemoryRouter initialEntries={[`/scan/${lane}`]}><Routes><Route path="/scan/:lane" element={<ScanPage />} /></Routes></MemoryRouter>
  </QueryClientProvider>);

beforeEach(() => { localStorage.clear(); vi.useRealTimers(); });
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); });

describe("Career Scan", () => {
  it("puts the CV picker before outcomes and sends the chosen file to the owned upload endpoint", async () => {
    mockServer([]); open("career");
    const picker = await screen.findByLabelText("Upload CV");
    const outcome = screen.getByRole("button", { name: "Prepare for interviews" });
    expect(picker.compareDocumentPosition(outcome) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    fireEvent.change(picker, { target: { files: [new File(["Python"], "resume.txt", { type: "text/plain" })] } });
    await waitFor(() => expect(api).toHaveBeenCalledWith("/scans/career/cv", { method: "POST", body: { filename: "resume.txt", content_base64: btoa("Python") } }));
    expect(await screen.findByText("resume.txt")).toBeTruthy();
  });
  it("is one light screen: optional CV, four outcomes, one note, and nothing else", async () => {
    mockServer([]);
    open("career");
    expect(await screen.findByRole("heading", { name: "What would help most right now?" })).toBeTruthy();
    for (const [, label] of OUTCOMES) expect(screen.getByRole("button", { name: label })).toBeTruthy();
    expect(screen.getByText("Upload CV")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Skip for now" })).toBeTruthy();
    expect(screen.getAllByRole("textbox")).toHaveLength(1);
    expect(screen.getByLabelText("Anything important to include? (optional)")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Backend/ })).toBeNull();          // no taxonomy grid at entry
    expect(screen.queryByText(/Also exploring/)).toBeNull();
    expect(screen.queryByRole("checkbox")).toBeNull();                                // no per-note AI checkbox
    expect(screen.queryByRole("button", { name: /AI Director|Draft my route|Continue/ })).toBeNull();   // no mode choice, no extra pages
    fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));
    expect(screen.queryByText("Upload CV")).toBeNull();
  });

  it("drafts the route as soon as an outcome is picked, showing a building state, then falls back plainly", async () => {
    const saved: { body?: unknown }[] = [];
    let release!: () => void;
    mockServer(saved, undefined, new Promise<void>((r) => { release = r; }));
    open("career");
    fireEvent.click(await screen.findByRole("button", { name: "Find / switch a job" }));
    expect(await screen.findByText("Building your route…")).toBeTruthy();
    await waitFor(() => expect(saved.length).toBe(1));
    expect((saved[0].body as { data: object }).data).toEqual({ outcome: "job_search" });
    release();
    expect(await screen.findByRole("heading", { name: "Your Career route" })).toBeTruthy();
    expect(screen.getByText(/couldn't answer, so this route was drafted from your answers/)).toBeTruthy();
    const posts = vi.mocked(api).mock.calls.filter(([p, o]) => p === "/scans/career/route/stream" && o?.method === "POST");
    expect(posts).toHaveLength(1);
    expect(posts[0][1]?.body).toBeUndefined();                                         // the server decides AI or fallback
  });

  it("shows a conflict chooser instead of overwriting another device's answers", async () => {
    mockServer([], new ApiError(409, "draft_conflict", "changed", { revision: 3, data: { outcome: "portfolio" } }));
    open("career");
    fireEvent.click(await screen.findByRole("button", { name: "Learn a skill" }));
    expect(await screen.findByRole("alert", {}, { timeout: 2000 })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Use the other device's answers" })).toBeTruthy();
    expect(screen.getByText(/Conflict: review changes/)).toBeTruthy();
  });
});

describe("Body Scan", () => {
  it("asks one question per screen and moves on by itself after a single choice", async () => {
    mockServer([]);
    open("workout");
    expect(await screen.findByRole("heading", { name: "What gets you moving?" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Skip sports" }));
    expect(await screen.findByRole("heading", { name: "What do you want to build?" })).toBeTruthy();
    const tile = screen.getByRole("button", { name: "Get stronger" });
    expect(tile.getAttribute("aria-describedby")).toBeTruthy();          // the line under the label describes it
    fireEvent.click(tile);
    expect(await screen.findByRole("heading", { name: "Where are you starting from?" }, { timeout: 2000 })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Back" }));
    expect(screen.getByRole("button", { name: "Get stronger" }).getAttribute("aria-pressed")).toBe("true");   // choice kept
  });
});

describe("Workout Scan", () => {
  it("caps sports at three and asks nothing medical", async () => {
    mockServer([]);
    open("workout");
    for (const k of ["badminton", "running", "cricket", "swimming"]) fireEvent.click(await screen.findByRole("button", { name: k }));
    expect(screen.getByRole("button", { name: "swimming" }).getAttribute("aria-pressed")).toBe("false");
    expect(screen.getByText("Sports and movement (3/3)")).toBeTruthy();
    expect(screen.queryByText(/injur(y|ies) name|diagnos|kidney|severity/i)).toBeNull();
  });
});
