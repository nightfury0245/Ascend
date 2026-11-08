import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Radar, Seg } from "../components/ui";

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
