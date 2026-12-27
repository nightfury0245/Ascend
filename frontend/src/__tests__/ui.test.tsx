import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { Radar, Seg } from "../components/ui";
import Onboarding, { shares } from "../pages/Onboarding";

vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed.", newKey: () => "k" }));

describe("Radar", () => {
  it("has six keyboard-accessible lanes, and none ever looks empty", () => {
    const onSelect = vi.fn();
    const { container } = render(<Radar data={[{ attribute: "money", level: 4, reach: 0.5, priority: "focus" }]} onSelect={onSelect} />);
    expect(screen.getAllByRole("button")).toHaveLength(6);
    fireEvent.keyDown(screen.getByRole("button", { name: "Open Money" }), { key: "Enter" });
    expect(onSelect).toHaveBeenCalledWith("money");
    const outer = container.querySelector("polygon")!.getAttribute("points")!.split(" ").map((p) => p.split(",").map(Number));
    const shape = container.querySelector(".poly")!.getAttribute("points")!.split(" ").map((p) => p.split(",").map(Number));
    const cx = (outer[0][0] + outer[3][0]) / 2, cy = (outer[0][1] + outer[3][1]) / 2, r = (p: number[]) => Math.hypot(p[0] - cx, p[1] - cy);
    shape.forEach((p, n) => expect(r(p) / r(outer[n])).toBeGreaterThanOrEqual(0.299));
  });
});

describe("Seg", () => {
  it("exposes the selected option with aria-pressed", () => {
    const onChange = vi.fn();
    render(<Seg label="Energy" value="low" onChange={onChange} options={[{ value: "low", label: "Low" }, { value: "high", label: "High" }]} />);
    expect(screen.getByRole("button", { name: "Low" }).getAttribute("aria-pressed")).toBe("true");
    fireEvent.click(screen.getByRole("button", { name: "High" }));
    expect(onChange).toHaveBeenCalledWith("high");
  });
});

describe("Onboarding", () => {
  const me = { id: "p", email: "p@example.com", display_name: "Asha", timezone: "Asia/Kolkata", title: "", onboarded: false, planner_uses_profile: true, planning_notice_pending: true, shape_quests: true, quiet_lines: true, mind_ai: false };
  it("needs no answer at all: everything starts Light", async () => {
    const done = vi.fn().mockResolvedValue(undefined);
    vi.mocked(api).mockResolvedValueOnce({});
    render(<Onboarding me={me} onDone={done} />);
    fireEvent.click(screen.getByRole("button", { name: "Begin" }));
    fireEvent.click(screen.getByRole("button", { name: "I’m not sure yet" }));
    fireEvent.click(screen.getByRole("button", { name: "Start my first mission" }));
    await waitFor(() => expect(done).toHaveBeenCalledOnce());
    expect(vi.mocked(api).mock.calls[0][1]?.body).toMatchObject({ north_star: null, capacity: { weekday_minutes: 20 },
      priorities: { body: "maintain", mind: "maintain", money: "maintain", relationships: "maintain", work: "maintain", learning: "maintain" } });
  });
  it("turns a lane up with taps and shares the week by strength", () => {
    const all = (p: "focus" | "maintain") => ({ body: p, mind: p, money: p, relationships: p, work: p, learning: p });
    expect(new Set(Object.values(shares(60, all("focus"))))).toEqual(new Set([70]));
    const s = shares(60, { ...all("maintain"), body: "focus", mind: "dormant" });
    expect(s.body).toBeGreaterThan(s.work);
    expect(s.mind).toBe(0);
  });
});
