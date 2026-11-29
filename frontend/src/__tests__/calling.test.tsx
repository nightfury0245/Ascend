import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { Calling } from "../components/Calling";
import InternetCallHost from "../components/InternetCallHost";
import { pcmWav, voiceIssue } from "../api/voiceAudio";

vi.mock("../api/client", () => ({ api: vi.fn(), issues: (e: Error) => e.message }));
let calls: { id: string; status: string; turns: number; awards_xp: false }[];
let ready: boolean;
const microphone = vi.fn();
beforeEach(() => {
  calls = []; ready = true;
  Object.defineProperty(navigator, "mediaDevices", { configurable: true, value: { getUserMedia: microphone } });
  vi.mocked(api).mockImplementation(async (path, opts) => {
    if (path === "/internet-calls/health") return { ready };
    if (path === "/internet-calls" && opts?.method === "POST") { calls = [{ id: "call-1", status: "ringing", turns: 0, awards_xp: false }]; return calls[0]; }
    if (path.endsWith("/end")) { calls = []; return { status: "declined" }; }
    return { configured: true, calls };
  });
});
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); microphone.mockReset(); vi.unstubAllGlobals(); });
function open() { render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><Calling /><InternetCallHost /></QueryClientProvider>); }
it("requests an internet call with explicit speech consent but no phone/provider or microphone access", async () => {
  open();
  await waitFor(() => expect((screen.getByRole("button", {name:"Call me in Ascend"}) as HTMLButtonElement).disabled).toBe(false));
  fireEvent.click(screen.getByRole("button", { name: "Call me in Ascend" }));
  await screen.findByRole("button", { name: "Answer" });
  expect(api).toHaveBeenCalledWith("/internet-calls", { method: "POST", body: { speech_consent: true } });
  expect(microphone).not.toHaveBeenCalled();
  expect(vi.mocked(api).mock.calls.some(([path]) => path.startsWith("/voice/"))).toBe(false);
});
it("declines without opening the microphone", async () => {
  calls = [{ id: "call-1", status: "ringing", turns: 0, awards_xp: false }]; open();
  fireEvent.click(await screen.findByRole("button", { name:"Decline" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/internet-calls/call-1/end", {method:"POST"}));
  expect(microphone).not.toHaveBeenCalled();
});
it("permission denial leaves the call unclaimed and never sends audio", async () => {
  calls = [{ id: "call-1", status: "ringing", turns: 0, awards_xp: false }];
  microphone.mockRejectedValue(new Error("Microphone permission denied")); open();
  fireEvent.click(await screen.findByRole("button", {name:"Answer"}));
  await screen.findByText("Microphone permission denied");
  expect(vi.mocked(api).mock.calls.some(([path]) => /answer|greeting|turn/.test(path))).toBe(false);
});
it("keeps calling unavailable while the speech worker warms", async () => {
  ready = false; open();
  await screen.findByText(/speech service is offline/);
  expect((screen.getByRole("button", {name:"Call me in Ascend"}) as HTMLButtonElement).disabled).toBe(true);
});
it("converts bounded browser PCM to real 16 kHz WAV frames", () => {
  const wav = Uint8Array.from(atob(pcmWav(new Float32Array(48000).fill(.5), 48000)), c => c.charCodeAt(0));
  const view = new DataView(wav.buffer);
  expect(view.getUint32(24,true)).toBe(16000);
  expect(view.getUint32(40,true)).toBe(32000);
  expect(view.getInt16(44,true)).toBe(16383);
  expect(wav.length).toBe(32044);
});

it("explains a phone capture failure without leaking raw exception details", () => {
  expect(voiceIssue(new DOMException("internal device trace", "NotReadableError"))).toBe("The microphone couldn't start on this device. No audio was sent.");
});

it("keeps a blocked spoken reply available for one-tap playback without recapturing speech", async () => {
  calls = [{ id: "call-1", status: "ringing", turns: 0, awards_xp: false }];
  const base = vi.mocked(api).getMockImplementation()!;
  vi.mocked(api).mockImplementation(async (path, opts) => {
    if (path.endsWith("/answer")) { calls[0] = {...calls[0],status:"active"}; return calls[0]; }
    if (path.endsWith("/greeting")) return {reply:"Hello from Ascend.",audio:"UklGRg=="};
    return base(path, opts);
  });
  const stopped = vi.fn(); microphone.mockResolvedValue({getTracks:()=>[{stop:stopped}]});
  let attempts=0;
  const playback=vi.fn(()=>++attempts===1?Promise.reject(new DOMException("gesture", "NotAllowedError")):Promise.resolve());
  const paused=vi.fn();
  vi.stubGlobal("Audio",class {play=playback;pause=paused;onended=null;onerror=null;});
  const NativeURL=URL;
  vi.stubGlobal("URL",class extends NativeURL {static createObjectURL=()=>"blob:test";static revokeObjectURL=vi.fn();});
  open(); fireEvent.click(await screen.findByRole("button",{name:"Answer"}));
  await screen.findByText("Your device blocked automatic audio. Tap Play reply to listen.");
  expect(stopped).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button",{name:"Play reply"}));
  await waitFor(()=>expect(playback).toHaveBeenCalledTimes(2));
  expect(microphone).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button",{name:"Hang up"}));
  await waitFor(()=>expect(api).toHaveBeenCalledWith("/internet-calls/call-1/end",{method:"POST"}));
  expect(paused).toHaveBeenCalled();
});
