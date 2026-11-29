import { afterEach, expect, it, vi } from "vitest";
import { api } from "../api/client";

afterEach(() => vi.unstubAllGlobals());
function stream(chunks: string[]) {
  const encoder = new TextEncoder();
  return new Response(new ReadableStream({ start(controller) {
    for (const c of chunks) controller.enqueue(encoder.encode(c));
    controller.close();
  } }), { headers: { "Content-Type": "text/event-stream" } });
}

it("shows progress but waits for the complete validated route frame", async () => {
  const status = vi.fn();
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(stream([
    'data: {"type":"status","message":"Checking…"}\n\n',
    'data: {"type":"route","rou', 'te":{"id":"checked-route"}}\n\n',
  ])));
  const result = await api("/scans/career/route/stream", { method: "POST", auth: false, onStatus: status });
  expect(status).toHaveBeenCalledWith("Checking…");
  expect(result).toEqual({ id: "checked-route" });
});
it("does not turn an interrupted or failed stream into a route", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(stream(['data: {"type":"status","message":"Checking"}\n\n']))
    .mockResolvedValueOnce(stream(['data: {"type":"error","code":"no_capacity","message":"No fitting time"}\n\n'])));
  await expect(api("/stream", { auth: false })).rejects.toMatchObject({ code: "stream_closed" });
  await expect(api("/stream", { auth: false })).rejects.toMatchObject({ code: "no_capacity" });
});
