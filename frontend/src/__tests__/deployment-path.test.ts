import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  document.cookie = "ps_csrf=; Max-Age=0; Path=/";
  document.cookie = "ascend_play_csrf=; Max-Age=0; Path=/play/";
  window.history.replaceState({}, "", "/");
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.resetModules();
});

it("sign-out and legacy cleanup in play preserve the root app's saved drafts", async () => {
  vi.stubEnv("BASE_URL", "/play/");
  vi.resetModules();
  localStorage.setItem("ps_scan_v1_root", "keep");
  localStorage.setItem("ps_scan_v3_root_career", "keep");
  localStorage.setItem("ascend:/play/:ps_scan_v3_new_career", "delete");
  const { clearLegacyScanDrafts, clearScanDrafts } = await import("../api/scanDraft");
  clearLegacyScanDrafts();
  clearScanDrafts();
  expect(localStorage.getItem("ps_scan_v1_root")).toBe("keep");
  expect(localStorage.getItem("ps_scan_v3_root_career")).toBe("keep");
  expect(localStorage.getItem("ascend:/play/:ps_scan_v3_new_career")).toBeNull();
  localStorage.clear();
});

it("keeps API calls under the deployed app path", async () => {
  vi.stubEnv("BASE_URL", "/play/");
  vi.resetModules();
  const fetcher = vi.fn().mockResolvedValue(new Response('{}', { headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", fetcher);
  const { api } = await import("../api/client");
  await api("/auth/status", { auth: false });
  expect(fetcher.mock.calls[0][0]).toBe("/play/api/v1/auth/status");
});

it("refreshes with its own CSRF cookie when the root site is signed in too", async () => {
  vi.stubEnv("BASE_URL", "/play/");
  vi.stubEnv("VITE_CSRF_COOKIE_NAME", "ascend_play_csrf");
  window.history.replaceState({}, "", "/play/");
  document.cookie = "ps_csrf=root-session; Path=/";
  document.cookie = "ascend_play_csrf=new-session; Path=/play/";
  vi.resetModules();
  const fetcher = vi.fn().mockResolvedValue(new Response('{"access_token":"synthetic"}', { headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", fetcher);
  const { refreshSession } = await import("../api/client");
  expect(await refreshSession()).toBe(true);
  expect(fetcher.mock.calls[0][0]).toBe("/play/api/v1/auth/refresh");
  expect(fetcher.mock.calls[0][1].headers["X-CSRF-Token"]).toBe("new-session");
});
