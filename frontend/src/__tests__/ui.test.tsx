import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { Radar, Seg } from "../components/ui";
import Onboarding from "../pages/Onboarding";

vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed." }));

describe("Radar", () => {
  it("has six keyboard-accessible axes that open an attribute", () => {
    const onSelect = vi.fn();
    render(<Radar data={[{ attribute: "wealth", development: 40 }]} onSelect={onSelect} />);
    const axes = screen.getAllByRole("button");
    expect(axes).toHaveLength(6);
    fireEvent.keyDown(screen.getByRole("button", { name: "Open Wealth" }), { key: "Enter" });
    expect(onSelect).toHaveBeenCalledWith("wealth");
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
  it("starts with two focused areas and sends a small default plan", async () => {
    const done = vi.fn().mockResolvedValue(undefined);
    vi.mocked(api).mockResolvedValueOnce({});
    render(<Onboarding me={{ id: "p", email: "p@example.com", display_name: "Player", timezone: "Asia/Kolkata", title: "", onboarded: false }} onDone={done} />);

    fireEvent.click(screen.getByRole("button", { name: "Start my plan" }));

    await waitFor(() => expect(api).toHaveBeenCalledWith("/onboarding/complete", expect.objectContaining({ method: "POST" })));
    const [, request] = vi.mocked(api).mock.calls[0];
    expect(request?.body).toMatchObject({
      priorities: { health: "focus", wealth: "focus", wisdom: "dormant", connection: "dormant", character: "dormant", contribution: "dormant" },
      capacity: { weekday_minutes: 30, weekend_minutes: 45 },
      development_areas: [{ attribute: "health", skill_key: "recovery" }, { attribute: "wealth", skill_key: "financial_discipline" }],
    });
    expect(done).toHaveBeenCalledOnce();
  });
});
