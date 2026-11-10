"""End-to-end journeys through the real website, backend and Postgres.

Run (from the repo root, with Postgres reachable and the frontend built):
    E2E_DATABASE_URL=postgresql+psycopg://postgres@localhost:5433/player_e2e pytest e2e -q

The server is started (and restarted) by the test itself, serving frontend/dist through FastAPI's
STATIC_DIR, so restart-without-data-loss is exercised for real.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DB = os.environ.get("E2E_DATABASE_URL", "postgresql+psycopg://postgres@localhost:5433/player_e2e")
PORT = int(os.environ.get("E2E_PORT", "8011"))
BASE = f"http://127.0.0.1:{PORT}"
SHOTS = ROOT / "e2e" / "screenshots"
EMAIL, PASSWORD = "player@example.com", "correct horse battery"


class Server:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.env = os.environ | {"DATABASE_URL": DB, "STATIC_DIR": str(ROOT / "frontend" / "dist"), "LOGIN_RATE_PER_MINUTE": "100"}

    def migrate_fresh(self) -> None:
        cwd = ROOT / "backend"
        subprocess.run([sys.executable, "-m", "alembic", "downgrade", "base"], cwd=cwd, env=self.env, check=True, capture_output=True)
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=cwd, env=self.env, check=True, capture_output=True)

    def start(self) -> None:
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
                                     cwd=ROOT / "backend", env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                if urllib.request.urlopen(f"{BASE}/api/v1/ready", timeout=1).status == 200:
                    return
            except Exception:
                time.sleep(0.1)
        raise RuntimeError("server did not start")

    def stop(self) -> None:
        if self.proc:
            self.proc.terminate()
            self.proc.wait(10)
            self.proc = None


@pytest.fixture(scope="module")
def server():
    s = Server()
    s.migrate_fresh()
    s.start()
    yield s
    s.stop()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def new_page(browser, width=1440, height=900) -> tuple[Page, list[str]]:
    ctx = browser.new_context(viewport={"width": width, "height": height}, timezone_id="Asia/Kolkata")
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "401" not in m.text else None)
    return page, errors


def shot(page: Page, name: str) -> None:
    SHOTS.mkdir(exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=True)


def onboard(page: Page) -> None:
    page.goto(BASE)
    page.get_by_label("Your name").fill("Dheeraj")
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Create Player").click()
    page.get_by_role("button", name="Begin").click()
    # North Star
    page.get_by_label("Your North Star").fill("Build a life of craft, freedom and the people I love")
    page.get_by_role("button", name="Craft", exact=True).click()
    page.get_by_role("button", name="Freedom", exact=True).click()
    page.get_by_role("button", name="Continue").click()
    # Priorities: Wealth and Wisdom focus, Contribution dormant
    page.get_by_role("group", name="Wealth priority").get_by_role("button", name="Focus").click()
    page.get_by_role("group", name="Wisdom priority").get_by_role("button", name="Focus").click()
    page.get_by_role("group", name="Health priority").get_by_role("button", name="Focus").click()
    expect(page.get_by_role("alert")).to_contain_text("Two Focus attributes at most")
    page.get_by_role("group", name="Contribution priority").get_by_role("button", name="Dormant").click()
    page.get_by_role("button", name="Continue").click()
    # Development areas: at least one per active attribute
    for skill in ["Endurance", "Earning Power", "Knowledge", "Friendship"]:
        page.get_by_role("button", name=skill, exact=True).first.click()
    page.get_by_role("group", name="Earning Power starting point").get_by_role("button", name="With help").click()
    page.get_by_role("button", name="Continue").click()
    # Goals: one per focus attribute, with milestones
    page.get_by_label("Goal", exact=True).fill("Land a senior engineering role")
    page.get_by_label("Attribute").select_option("career")
    page.get_by_label("Skill it builds").select_option("earning_power")
    page.get_by_label("Milestones, one per line (optional)").fill("Finish DSA basics\nMock interviews")
    page.get_by_label("Specialisations (optional)").fill("Graphs, System Design")
    page.get_by_role("button", name="Add another goal").click()
    page.locator("#g1").fill("Run a 10k")
    page.locator("#ga1").select_option("workout")
    page.locator("#gs1").select_option("endurance")
    page.get_by_role("button", name="Continue").click()
    # Time
    page.get_by_label("Focus minutes on weekdays").fill("120")
    page.get_by_label("Focus minutes at weekends").fill("180")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("2 main quests")).to_be_visible()
    with page.expect_response("**/api/v1/onboarding/complete") as resp:
        page.get_by_role("button", name="Register me").click()
    assert resp.value.status == 201, resp.value.text()
    expect(page.get_by_role("link", name=re.compile("North Star"))).to_be_visible(timeout=15000)


def test_full_journey(server, browser):
    page, errors = new_page(browser)
    onboard(page)
    shot(page, "01-status-1440")

    # Today has a plan with quests; open the first core quest and run it.
    today = page.locator("section.win", has=page.get_by_role("heading", name="Today"))
    expect(today.locator(".q").first).to_be_visible()
    lvl_before = page.locator(".lvl b").first.inner_text()
    page.get_by_role("button", name="Add quest").first.click()
    page.get_by_label("Title").fill("Solve two graph problems")
    page.get_by_label("Attribute").select_option("career")
    page.get_by_label("Skill it builds").select_option(label="Earning Power")
    page.get_by_role("group", name="Difficulty").get_by_role("button", name="3 Stretch").click()
    page.get_by_label("Estimated minutes").fill("40")
    page.get_by_role("button", name="Add quest").last.click()
    expect(page.locator(".toast")).to_contain_text("today's plan")
    page.get_by_role("button", name=re.compile("^Solve two graph problems")).first.click()
    page.get_by_role("button", name="Start quest").click()
    focus = page.get_by_role("dialog", name=re.compile("^Focus"))
    expect(focus.get_by_role("timer")).to_be_visible()
    focus.get_by_role("button", name="Pause").click()
    expect(focus.get_by_role("button", name="Resume")).to_be_visible()
    focus.get_by_role("button", name="Resume").click()
    focus.get_by_role("button", name="I'm stuck").click()
    expect(focus.get_by_text("Being stuck is part of the work")).to_be_visible()
    focus.get_by_role("button", name="Keep going").click()
    focus.get_by_role("button", name="Finish").click()
    # Debrief
    page.get_by_label("Minutes actually spent").fill("45")
    page.get_by_role("group", name="Help used").get_by_role("button", name="A hint").click()
    page.get_by_label("What did you learn? (optional)").fill("BFS needs a visited set before enqueue")
    page.get_by_role("button", name="Record result").click()
    reward = page.get_by_role("dialog", name="Quest result")
    expect(reward).to_contain_text("XP")
    expect(reward).to_contain_text("Evidence logged")
    shot(page, "02-reward")
    page.get_by_role("button", name="Continue").click()
    while page.locator(".cine").count():
        page.locator(".cine").get_by_role("button", name="Continue").click()
    expect(page.get_by_role("button", name=re.compile("^Solve two graph problems.*Done"))).to_be_visible()
    assert int(page.locator(".lvl b").first.inner_text()) >= int(lvl_before)

    # Skip a quest with a reason; check in with low energy (adaptive replanning).
    planned = today.locator(".q:not(.done):not(.sealed)")
    if planned.count():
        planned.first.click()
        page.get_by_role("button", name="Skip").click()
        page.get_by_role("button", name="Low energy").click()
        page.get_by_role("button", name="Skip it").click()
        expect(page.locator(".toast")).to_contain_text("Skipped")
    page.get_by_role("group", name="Energy").get_by_role("button", name="Low").click()
    page.get_by_role("button", name="Replan").click()
    expect(page.locator(".toast")).to_contain_text("rebuilt")

    # Attributes: radar → Career → skills constellation → Career Skills detail with evidence.
    page.get_by_role("link", name="Attributes").first.click()
    page.get_by_role("button", name="Open Career").click()
    expect(page.get_by_role("heading", name="Career", level=1)).to_be_visible()
    page.get_by_role("button", name=re.compile("^Earning Power")).click()
    expect(page.get_by_text("Evidence ledger")).to_be_visible()
    expect(page.locator(".ev").first).to_be_visible()
    shot(page, "03-attribute-career")
    page.get_by_role("tab", name="History").click()
    expect(page.get_by_role("img", name=re.compile("Career development"))).to_be_visible()
    page.get_by_role("tab", name="System log").click()

    # Main quests: complete a milestone, add a new goal.
    page.get_by_role("link", name="Quests").first.click()
    page.get_by_role("link", name="Main quests").click()
    page.get_by_role("button", name=re.compile("Land a senior engineering role")).click()
    page.get_by_role("button", name="Complete milestone Finish DSA basics").click()
    expect(page.locator(".toast")).to_contain_text("Milestone reached")
    page.get_by_role("button", name="New main quest").click()
    page.locator("#gt").fill("Call my parents every week")
    page.locator("#gat").select_option("relationships")
    page.locator("#gsk").select_option("family")
    page.get_by_role("button", name="Accept main quest").click()
    expect(page.locator(".toast")).to_contain_text("Main quest accepted")
    shot(page, "04-main-quests")

    # Chronicle: reflection.
    page.get_by_role("link", name="Chronicle").first.click()
    page.get_by_label("What went well?").fill("Got through graphs")
    page.get_by_role("button", name="Save reflection").click()
    expect(page.locator(".toast")).to_contain_text("Reflection saved")
    page.get_by_role("link", name="System log").click()
    expect(page.locator(".logi").first).to_be_visible()

    # Player: protected time and capacity persist.
    page.get_by_role("link", name="Player").first.click()
    page.get_by_label("Focus minutes on weekdays").fill("100")
    page.get_by_role("button", name="Save capacity").click()
    expect(page.locator(".toast")).to_contain_text("Capacity saved")
    shot(page, "05-player")

    assert not [e for e in errors if "Failed to load resource" not in e], errors

    # Restart the server: everything must still be there, and the session must survive (refresh cookie).
    server.stop()
    server.start()
    page.goto(BASE + "/quests/main")
    expect(page.get_by_role("button", name=re.compile("Land a senior engineering role"))).to_be_visible(timeout=15000)
    expect(page.get_by_role("button", name=re.compile("Call my parents every week"))).to_be_visible()
    page.goto(BASE + "/")
    expect(page.get_by_role("button", name=re.compile("^Solve two graph problems.*Done"))).to_be_visible()

    # Sign out and back in.
    page.goto(BASE + "/player")
    page.get_by_role("button", name="Sign out").click()
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("button", name="Sign out")).to_be_visible()   # back where they were
    page.context.close()


@pytest.mark.parametrize("width,height,name", [(390, 844, "mobile"), (768, 1024, "tablet"), (1440, 900, "desktop")])
def test_responsive(server, browser, width, height, name):
    page, errors = new_page(browser, width, height)
    page.goto(BASE)
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("link", name=re.compile("North Star"))).to_be_visible()
    for path in ["/", "/attributes", "/attributes/career", "/quests", "/chronicle", "/player"]:
        page.goto(BASE + path)
        page.wait_for_load_state("networkidle")
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"{path} overflows horizontally by {overflow}px at {width}px"
        shot(page, f"r-{name}-{path.strip('/').replace('/', '-') or 'status'}")
    nav = page.locator(".tabbar" if width <= 760 else ".rail")
    expect(nav).to_be_visible()
    assert not errors, errors
    page.context.close()


def test_works_without_llm_and_rejects_wrong_password(server, browser):
    page, _ = new_page(browser)
    page.goto(BASE)
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill("not the password")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("alert")).to_be_visible()
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("link", name=re.compile("North Star"))).to_be_visible()
    page.goto(BASE + "/quests/main")
    page.get_by_role("button", name="New main quest").click()
    page.locator("#gt").fill("Read twelve books this year")
    page.get_by_role("button", name="Suggest structure").click()   # AI is off: deterministic fallback fills it in
    expect(page.locator("#gsk")).not_to_have_value("")
    page.context.close()
