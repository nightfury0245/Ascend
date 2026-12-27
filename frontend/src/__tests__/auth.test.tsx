import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import AuthScreen from "../pages/Auth";
import { api } from "../api/client";

vi.mock("../api/client", () => ({ api: vi.fn(), issues: () => "Request failed", setAccessToken: vi.fn() }));
afterEach(() => { cleanup(); vi.mocked(api).mockReset(); });

it("lets a returning user switch to signup and back while retaining their email", async () => {
  const done = vi.fn().mockResolvedValue(undefined);
  vi.mocked(api).mockResolvedValue({ access_token: "synthetic" });
  render(<AuthScreen setup={false} options={{ registration_open: true, privacy_version: "v1" }} onDone={done} />);
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "new@example.com" } });
  fireEvent.click(screen.getByRole("button", { name: "Sign up" }));
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("new@example.com");
  fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "New player" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "synthetic password" } });
  fireEvent.click(screen.getByRole("checkbox", { name: "I’ve read this" }));
  fireEvent.click(screen.getByRole("button", { name: "Create Player" }));
  await waitFor(() => expect(api).toHaveBeenCalledWith("/auth/setup", expect.objectContaining({ body: expect.objectContaining({ display_name: "New player", email: "new@example.com", privacy_version: "v1" }), auth: false })));
  await waitFor(() => expect(done).toHaveBeenCalledOnce());
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(screen.getByRole("heading", { name: "Welcome back" })).toBeTruthy();
  expect((screen.getByLabelText("Password") as HTMLInputElement).value).toBe("");
});

it("shows both entry modes on an empty server and honors a closed registration policy", () => {
  const done = vi.fn();
  const view = render(<AuthScreen setup={true} options={{ registration_open: false }} onDone={done} />);
  expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  view.unmount();
  render(<AuthScreen setup={false} options={{ registration_open: false }} onDone={done} />);
  expect(screen.queryByRole("button", { name: "Sign up" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Forgot password" })).toBeNull();
  expect(screen.getByText("Account creation is closed on this server.")).toBeTruthy();
});

it("opens an invite link on sign-up with the code filled in, then clears it from the address", async () => {
  vi.mocked(api).mockResolvedValue({ access_token: "synthetic" });
  window.location.hash = "#invite=ABCD-EFGH-JKMN";
  const done = vi.fn().mockResolvedValue(undefined);
  render(<AuthScreen setup={false} options={{ registration_open: false, invite_only: true, privacy_version: "v1" }} onDone={done} />);
  expect((screen.getByLabelText("Invite code") as HTMLInputElement).value).toBe("ABCD-EFGH-JKMN");
  fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Priya" } });
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: "p@example.com" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "synthetic password" } });
  fireEvent.click(screen.getByRole("checkbox", { name: "I’ve read this" }));
  fireEvent.click(screen.getByRole("button", { name: "Create Player" }));
  await waitFor(() => expect(done).toHaveBeenCalledOnce());
  expect(vi.mocked(api).mock.calls[0][1]?.body).toMatchObject({ invite_code: "ABCD-EFGH-JKMN" });
  expect(window.location.hash).toBe("");
});

it("sets a new password with a code, and catches two that differ", async () => {
  vi.mocked(api).mockResolvedValue(undefined);
  render(<AuthScreen setup={false} options={{ registration_open: false, password_reset: true }} onDone={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Forgot password" }));
  const set = (l: string, value: string) => fireEvent.change(screen.getByLabelText(l), { target: { value } });
  set("Email", "p@example.com"); set("One-time code", "ABCD-EFGH-JKMN"); set("New password", "a new passphrase"); set("New password again", "another one");
  fireEvent.click(screen.getByRole("button", { name: "Save new password" }));
  expect(screen.getByRole("alert").textContent).toContain("don’t match");
  expect(api).not.toHaveBeenCalled();
  set("New password again", "a new passphrase");
  fireEvent.click(screen.getByRole("button", { name: "Save new password" }));
  await waitFor(() => expect(screen.getByRole("status").textContent).toContain("Password changed"));
  expect((screen.getByLabelText("Email") as HTMLInputElement).value).toBe("p@example.com");
});
