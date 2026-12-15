import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import InstallPrompt from "../components/InstallPrompt";

afterEach(() => { cleanup(); localStorage.clear(); Reflect.deleteProperty(navigator, "standalone"); });
const offer = () => {
  const e = Object.assign(new Event("beforeinstallprompt", { cancelable: true }), { prompt: vi.fn().mockResolvedValue({}) });
  act(() => { window.dispatchEvent(e); });
  return e;
};

it("asks only when the browser can install, and installs on tap", () => {
  const { container } = render(<InstallPrompt />);
  expect(container.textContent).toBe("");
  const e = offer();
  fireEvent.click(screen.getByRole("button", { name: "Install" }));
  expect(e.prompt).toHaveBeenCalledOnce();
  expect(container.textContent).toBe("");
});

it("remembers Not now", () => {
  render(<InstallPrompt />); offer();
  fireEvent.click(screen.getByRole("button", { name: "Not now" }));
  cleanup();
  const { container } = render(<InstallPrompt />); offer();
  expect(container.textContent).toBe("");
});

it("shows the manual steps on iPhone, and nothing once opened from the home screen", () => {
  Object.defineProperty(navigator, "standalone", { value: false, configurable: true });
  render(<InstallPrompt />);
  screen.getByText(/Add to Home Screen/);
  cleanup();
  Object.defineProperty(navigator, "standalone", { value: true, configurable: true });
  expect(render(<InstallPrompt />).container.textContent).toBe("");
});
