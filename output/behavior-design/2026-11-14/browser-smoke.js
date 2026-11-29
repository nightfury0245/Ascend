// Real OLE-built assets, synthetic browser-only API fixtures. No account/quest/database mutations.
async (page) => {
  const q = { id: "00000000-0000-0000-0000-000000000001", title: "Rewrite one truthful CV bullet",
    description: "Open your own CV draft.\nRewrite one bullet to describe your action and actual result.",
    expected_outcome: "One truthful bullet saved", completion_criteria: ["One truthful bullet saved"],
    attribute: "career", kind: "daily", status: "planned", difficulty: 2, estimated_minutes: 5, minimum_minutes: 2,
    reschedule_count: 0, active_seconds: 0, resumed_at: null, source: "user", xp_awarded: 0, version: 1 };
  let plan = null;
  let revision = 0;
  const calls = [];
  const value = () => ({ plan, eligible: true, suggestion: { quest_hash: "a".repeat(64), first_step: "Open your own CV draft.",
    cues: [{ key: "open_quest", text: "I open this quest" }, { key: "after_breakfast", text: "I finish breakfast" }, { key: "after_work", text: "I finish work or study" }] } });
  await page.route("**/api/v1/**", async route => {
    const req = route.request();
    const path = new URL(req.url()).pathname.replace("/api/v1", "");
    calls.push({ path, method: req.method() });
    let body = {};
    if (path === "/auth/refresh") body = { access_token: "synthetic-browser-fixture", expires_in: 600 };
    else if (path === "/me") body = { id: "synthetic", display_name: "Synthetic player", email: "synthetic@example.test", onboarded: true, timezone: "Asia/Kolkata" };
    else if (path === "/quests") body = [q];
    else if (path.endsWith("/action-plan")) {
      if (req.method() === "PUT") {
        const input = req.postDataJSON();
        plan = { revision: "r" + (++revision), cue_key: input.cue_key, cue_text: "I finish breakfast",
          first_step: "Open your own CV draft.", stale: false, rehearsed_at: input.rehearsed ? "2026-11-14T00:00:00Z" : null };
      }
      if (req.method() === "DELETE") plan = null;
      body = value();
    } else if (path === "/goals") body = [];
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("http://127.0.0.1:18080/quests/all");
  await page.getByRole("button", { name: /Rewrite one truthful CV bullet/ }).click();
  if (!await page.getByRole("button", { name: "Start quest", exact: true }).isVisible()) throw Error("Immediate start missing");
  if (calls.some(c => c.path.endsWith("/action-plan"))) throw Error("Collapsed plan fetched prematurely");
  await page.getByText("Plan my next start · optional").click();
  const cue = page.getByRole("button", { name: "I finish breakfast", exact: true });
  await cue.focus(); await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Save start plan", exact: true }).click();
  await page.getByText("Saved start plan", { exact: true }).waitFor();
  if (plan.rehearsed_at) throw Error("Rehearsal was inferred");
  await page.screenshot({ path: "output/behavior-design/2026-11-14/start-plan-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  if (overflow) throw Error("Horizontal mobile overflow");
  await page.screenshot({ path: "output/behavior-design/2026-11-14/start-plan-mobile.png", fullPage: true });
  await page.reload();
  await page.getByRole("button", { name: /Rewrite one truthful CV bullet/ }).click();
  await page.getByText("Plan my next start · optional").click();
  await page.getByText("Saved start plan", { exact: true }).waitFor();
  await page.getByRole("button", { name: "Remove plan", exact: true }).click();
  await page.getByText("Saved start plan", { exact: true }).waitFor({ state: "hidden" });
  if (calls.some(c => /\/(start|complete|voice)/.test(c.path))) throw Error("Unexpected game/call action");
  return { browser_api: "synthetic fixtures only", desktop: "1280x900", mobile: "390x844",
    immediate_start: true, keyboard_cue: true, save_reload_remove: true, horizontal_overflow: overflow,
    no_game_or_call_actions: true };
}
