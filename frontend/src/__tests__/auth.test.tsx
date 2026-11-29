import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import AuthScreen from "../pages/Auth";
import { api } from "../api/client";

vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed", setAccessToken: vi.fn() }));
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); });

it("lets a returning user switch to signup and back while retaining their email", async () => {
  const done = vi.fn().mockResolvedValue(undefined);
  vi.mocked(api).mockResolvedValue({ access_token: "synthetic" });
  render(<AuthScreen setup={false} registrationOpen onDone={done} />);
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "new@example.com" } });
  fireEvent.click(screen.getByRole("button", { name: "Sign up" }));
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("new@example.com");
  fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "New player" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "synthetic password" } });
  fireEvent.click(screen.getByRole("button", { name: "Create Player" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/auth/setup", expect.objectContaining({ body: expect.objectContaining({ display_name: "New player", email: "new@example.com" }), auth: false })));
  await waitFor(() => expect(done).toHaveBeenCalledOnce());
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(screen.getByRole("heading", { name: "Welcome back" })).toBeTruthy();
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
});

it("shows both entry modes on an empty server and honors a closed registration policy", () => {
  const done = vi.fn();
  const view = render(<AuthScreen setup={true} onDone={done} />);
  expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  view.unmount();
  render(<AuthScreen setup={false} registrationOpen={false} onDone={done} />);
  expect((screen.getByRole("button", { name: "Sign up" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText("Account creation is closed on this server.")).toBeTruthy();
});
