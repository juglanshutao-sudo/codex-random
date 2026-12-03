"""Run with python -B tests/replay_storage.py (system Chromium and Python Playwright)."""
import hashlib
import json
import shutil
import unittest
from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect, sync_playwright

from browser import ROOT, site


def saved(page):
    return page.evaluate("localStorage.getItem('island-after.v1')")


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def new_study(page):
    page.click("#new")
    page.select_option("#pickchart", "hinge")
    page.click("#start")
    expect(page.locator("#chartname")).to_have_text("The Hinge")


class ReplayStorage(unittest.TestCase):
    def check_pages(self, context, url):
        replay = context.new_page()
        replay.goto(url)
        replay.click("#filemenu")
        with replay.expect_file_chooser() as chooser:
            replay.click("#import")
        chooser.value.set_files(ROOT / "examples/narrows-crossing.json")
        expect(replay.locator("#turnheading")).to_have_text("Tide wins")
        jump = replay.get_by_role("button", name="Before turn 21 · Coral had a winning alternative.")

        # A single tab must still resume its own position after reload.
        jump.click()
        replay.reload()
        expect(replay.locator("#replaylabel")).to_have_text("20 / 22")
        replay.click("#live")

        active = context.new_page()
        active.goto(url)
        new_study(active)
        active.click("#cell-25")
        active.reload()
        expect(active.locator("#turnheading")).to_have_text("Seal a square")
        active.click("#cell-24")
        expect(active.locator("#replaylabel")).to_have_text("2 / 2")
        before = saved(active)
        self.assertEqual(json.loads(before)["record"]["chart"], "hinge")

        jump.click()
        expect(replay.locator("#replaylabel")).to_have_text("20 / 22")
        after_jump = saved(active)
        active.reload()
        expect(active.locator("#cell-48")).to_be_attached()
        print(f"{url.rsplit('/', 1)[-1]}: {digest(before)} -> {digest(after_jump)}; "
              f"refresh: {active.locator('#chartname').inner_text()} {active.locator('#replaylabel').inner_text()}",
              flush=True)
        self.assertEqual(after_jump, before, "The debrief jump changed the active tab's saved bytes")
        expect(active.locator("#chartname")).to_have_text("The Hinge")
        expect(active.locator("#replaylabel")).to_have_text("2 / 2")

        replay.click("#tablebtn")
        replay.select_option("#candidate", label="D3 → C3 · seal A3 · win")
        replay.click("#linenext")
        expect(replay.locator("#linecaption")).to_have_text("Coral: D3 → C3 · seal A3.")
        replay.click("#close")
        for button in ("#prev", "#next", "#overlay", "#live", "#log button"):
            replay.locator(button).first.click()
            self.assertEqual(saved(active), before, button)
        replay.reload()
        expect(replay.locator("#chartname")).to_have_text("The Hinge")
        expect(replay.locator("#replaylabel")).to_have_text("2 / 2")
        self.assertEqual(saved(active), before)

        # A real third move must persist, including after a refresh.
        active.click("#cell-31")
        active.click("#cell-38")
        expect(active.locator("#turnheading")).to_have_text("Coral wins")
        advanced = saved(active)
        self.assertEqual(json.loads(advanced)["record"]["moves"],
                         json.loads(before)["record"]["moves"] + [{"to": 31, "seal": 38}])
        active.reload()
        expect(active.locator("#turnheading")).to_have_text("Coral wins")
        expect(active.locator("#replaylabel")).to_have_text("3 / 3")
        self.assertEqual(saved(active), advanced)
        print(f"  legal move persisted: {digest(advanced)}", flush=True)

    def check_queued_reply(self, context, url):
        replay = context.new_page()
        active = context.new_page()
        active.goto(url)
        # Hold only this tab's clock so B can start a game after A queues its reply.
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        replay.clock.install(time=start)
        replay.clock.pause_at(start + timedelta(seconds=1))
        replay.goto(url)
        opening = json.loads((ROOT / "examples/hinge-finish.json").read_text())
        opening["moves"] = opening["moves"][:1]
        replay.click("#filemenu")
        replay.set_input_files("#importfile", {
            "name": "unfinished.json", "mimeType": "application/json",
            "buffer": json.dumps(opening).encode(),
        })
        replay.click("#prev")
        expect(replay.locator("#replaylabel")).to_have_text("0 / 1")
        replay.click("#live")
        expect(replay.locator("#turnheading")).to_have_text("Tide is thinking")
        new_study(active)
        before = saved(active)
        replay.clock.run_for(1000)
        self.assertEqual(saved(active), before, "The old navigator reply replaced the new game")
        active.reload()
        expect(active.locator("#replaylabel")).to_have_text("0 / 0")

    def test_same_origin_tabs(self):
        with site() as url, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
            try:
                for entry in ("index.html", "offline.html"):
                    for check in (self.check_pages, self.check_queued_reply):
                        with self.subTest(entry=entry, check=check.__name__):
                            context = browser.new_context()
                            try:
                                check(context, url + entry)
                            finally:
                                context.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
