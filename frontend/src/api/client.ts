/* API client. The access token lives in memory only; the refresh token is an HttpOnly cookie.
   On 401 the client refreshes once (with the CSRF header) and retries. */

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;
  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const BASE = import.meta.env.BASE_URL.replace(/\/$/, "") + "/api/v1";
let accessToken: string | null = null;
let refreshing: Promise<boolean> | null = null;
let onSignedOut: (() => void) | null = null;

export function setSignedOutHandler(fn: () => void) { onSignedOut = fn; }
export function setAccessToken(token: string | null) { accessToken = token; }
export function hasAccessToken() { return accessToken !== null; }

function cookie(name: string): string | null {
  const m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return m ? decodeURIComponent(m[1]) : null;
}

export function newKey(): string {
  return (crypto as Crypto & { randomUUID?: () => string }).randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export async function refreshSession(): Promise<boolean> {
  if (!refreshing) {
    refreshing = (async () => {
      try {
        const r = await fetch(`${BASE}/auth/refresh`, {
          method: "POST", credentials: "same-origin",
          headers: { "X-CSRF-Token": cookie(import.meta.env.VITE_CSRF_COOKIE_NAME || "ps_csrf") ?? "" },
        });
        if (!r.ok) { accessToken = null; return false; }
        const data = await r.json();
        accessToken = data.access_token;
        return true;
      } catch { return false; }
      finally { setTimeout(() => { refreshing = null; }, 0); }
    })();
  }
  return refreshing;
}

export interface RequestOptions {
  signal?: AbortSignal;
  method?: string;
  body?: unknown;
  ifMatch?: number | string;
  idempotencyKey?: string;
  auth?: boolean;
  onStatus?: (message: string) => void;
}

export async function api<T = unknown>(path: string, opts: RequestOptions = {}, retried = false): Promise<T> {
  const headers: Record<string, string> = { Accept: opts.onStatus ? "text/event-stream" : "application/json" };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (opts.auth !== false && accessToken) headers.Authorization = `Bearer ${accessToken}`;
  if (opts.ifMatch !== undefined) headers["If-Match"] = String(opts.ifMatch);
  if (opts.idempotencyKey) headers["Idempotency-Key"] = opts.idempotencyKey;
  let res: Response;
  try {
    res = await fetch(BASE + path, { method: opts.method ?? "GET", headers, credentials: "same-origin", signal: opts.signal,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  } catch {
    throw new ApiError(0, "network", "Can't reach the System. Check your connection and try again.");
  }
  if (res.status === 401 && opts.auth !== false && !retried) {
    if (await refreshSession()) return api<T>(path, opts, true);
    onSignedOut?.();
  }
  if (res.status === 204) return undefined as T;
  if (res.ok && res.headers.get("Content-Type")?.includes("text/event-stream")) {
    if (!res.body) throw new ApiError(0, "stream_closed", "The route connection closed. Your scan is saved.");
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let route: T | undefined;
    try {
      for (;;) {
        const { value, done } = await reader.read();
        buffer += decoder.decode(value, { stream: !done });
        const frames = buffer.split("\n\n");
        buffer = frames.pop() ?? "";
        for (const frame of frames) {
          const line = frame.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          const event = JSON.parse(line.slice(6));
          if (event.type === "error") throw new ApiError(400, event.code, event.message);
          if (event.type === "status" && typeof event.message === "string") opts.onStatus?.(event.message);
          if (event.type === "route") route = event.route as T;
        }
        if (done) break;
      }
    } finally { await reader.cancel().catch(() => undefined); reader.releaseLock(); }
    if (!route) throw new ApiError(0, "stream_closed", "The route connection closed before a checked route arrived. Try again.");
    return route;
  }
  let data: unknown = null;
  const text = await res.text();
  if (text) { try { data = JSON.parse(text); } catch { data = null; } }
  if (!res.ok) {
    const err = (data as { error?: { code: string; message: string; details?: Record<string, unknown> } } | null)?.error;
    throw new ApiError(res.status, err?.code ?? "http_error", err?.message ?? `Something went wrong (${res.status}).`, err?.details ?? {});
  }
  return data as T;
}

export function issues(e: unknown): string {
  if (e instanceof ApiError) {
    const list = (e.details?.issues as { field: string; message: string }[] | undefined) ?? [];
    return list.length ? `${e.message} ${list.map((i) => `${i.field}: ${i.message}`).join("; ")}` : e.message;
  }
  return "Something went wrong. Try again.";
}
