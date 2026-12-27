import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, api } from "../api/client";
import { clearScanDrafts, useScanDraft } from "../api/scanDraft";

vi.mock("../api/client", () => ({ api: vi.fn(), ApiError: class extends Error {
  constructor(public status: number, public code: string, message: string, public details: Record<string, unknown> = {}) { super(message); }
} }));
const view = (revision = 0, data = {}) => ({ lane: "work", status: "draft", revision, data, missing: [], capacity: { weekday_minutes: 10 }, proposal: null, accepted: null });
beforeEach(() => { localStorage.clear(); vi.mocked(api).mockReset(); });
afterEach(cleanup);

it("does not restore another account's draft and clears device copies on explicit sign-out", async () => {
  localStorage.setItem("ps_scan_v3_other_work", JSON.stringify({ base: 0, dirty: true, data: { note: "Other account private note" } }));
  vi.mocked(api).mockResolvedValue(view());
  const { result } = renderHook(() => useScanDraft("work", "current"));
  await waitFor(() => expect(result.current.state).toBe("saved"));
  expect(result.current.data).toEqual({});
  clearScanDrafts();
  expect(localStorage.getItem("ps_scan_v3_other_work")).toBeNull();
});

it("serializes overlapping saves using the returned revision", async () => {
  let release!: (v: unknown) => void;
  const revisions: number[] = [];
  vi.mocked(api).mockImplementation(async (_path, opts) => {
    if (opts?.method !== "PUT") return view();
    const body = opts.body as { revision: number; data: object };
    revisions.push(body.revision);
    if (revisions.length === 1) return new Promise((r) => { release = r; });
    return view(body.revision + 1, body.data);
  });
  const { result } = renderHook(() => useScanDraft("work", "current"));
  await waitFor(() => expect(result.current.state).toBe("saved"));
  act(() => result.current.update({ note: "first" }));
  let first!: Promise<void>;
  act(() => { first = result.current.flush(); });
  await waitFor(() => expect(revisions).toEqual([0]));
  act(() => result.current.update({ note: "second" }));
  let second!: Promise<void>;
  act(() => { second = result.current.flush(); });
  await act(async () => { release(view(1, { note: "first" })); await first; await second; });
  expect(revisions).toEqual([0, 1]);
  expect(result.current.view?.data).toEqual({ note: "second" });
});

it("keeps an offline draft and stops route generation when a save fails", async () => {
  vi.mocked(api).mockImplementation(async (_path, opts) => {
    if (opts?.method === "PUT") throw new ApiError(0, "network", "Offline");
    return view();
  });
  const { result } = renderHook(() => useScanDraft("work", "current"));
  await waitFor(() => expect(result.current.state).toBe("saved"));
  act(() => result.current.update({ note: "Keep this" }));
  await act(async () => { await expect(result.current.flush()).rejects.toMatchObject({ code: "network" }); });
  expect(result.current.state).toBe("offline");
  expect(JSON.parse(localStorage.getItem("ps_scan_v3_current_work")!).data).toEqual({ note: "Keep this" });
});

it("reads a draft cached under an old lane name once, then keeps it under the new one", async () => {
  vi.mocked(api).mockResolvedValue(view());
  localStorage.setItem("ps_scan_v3_current_career", JSON.stringify({ base: 0, dirty: true, data: { note: "From before" } }));
  const { result } = renderHook(() => useScanDraft("work", "current"));
  await waitFor(() => expect(result.current.data).toEqual({ note: "From before" }));
  expect(localStorage.getItem("ps_scan_v3_current_career")).toBeNull();
});
