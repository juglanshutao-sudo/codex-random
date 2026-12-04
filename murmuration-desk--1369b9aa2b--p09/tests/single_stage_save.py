"""Play a complete flight on one tab. Pass --root to run against an archived build."""
import argparse
import json
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check(page):
    save_key = "murmuration.play.v1"
    inlet = [0, 3, 0, 0, 0]
    tower = [0, 0, 0, 0, 2, 3]
    harbor = [1]
    records = {}

    def saved():
        return page.evaluate("key => JSON.parse(localStorage.getItem(key))", save_key)

    def select(stage):
        tab = page.locator("#atlas button").nth(stage)
        tab.click()
        expect(tab).to_have_attribute("aria-current", "true")

    def advance(action):
        turn = page.locator("#turn")
        previous_turn = turn.inner_text()
        page.locator("#actions button").nth(action).click()
        page.locator("#advance").click()
        expect(turn).not_to_have_text(previous_turn)

    def verify(point, route, best):
        state = saved()
        assert state["stage"] == 0, (point, state)
        assert state["logs"] == [route, tower, harbor], (point, state)
        assert state["best"] == [best, 8, 0], (point, state)
        records[point] = state

    # Establish both an unrelated best and an unfinished flight using just the controls.
    select(1)
    for action in tower:
        advance(action)
    expect(page.locator("#tally")).to_have_text("8 / 7")
    select(2)
    advance(1)
    select(0)
    verify("start", [], 0)
    page.locator("#actions button").nth(2).click()
    expect(page.locator("#prediction")).to_contain_text("中杆")
    verify("preview", [], 0)
    for length, action in enumerate(inlet, 1):
        advance(action)
        verify(f"advance_{length}", inlet[:length], 8 if length == 5 else 0)
    expect(page.locator("#outcome")).to_have_text("本关归巢成功")
    expect(page.locator("#tally")).to_have_text("8 / 6")
    page.reload()
    expect(page.locator("#turn")).to_have_text("航程结束")
    verify("reload_finished", inlet, 8)

    page.locator("#replayLink").click()
    page.locator("#scrub").press("Home")
    expect(page.locator("#frameText")).to_contain_text("累计 0 只归巢")
    page.locator("#altTrack").click()
    page.locator("#scrub").press("End")
    alternate = page.locator("#frameText").inner_text()
    assert "对照路线" in alternate and "累计 8 只归巢" not in alternate, alternate
    verify("alternate_replay", inlet, 8)
    # Export with the alternative on screen: the downloaded log must describe the actual flight.
    with page.expect_download() as download:
        page.locator("#export").click()
    log = Path(download.value.path()).read_text(encoding="utf-8")
    actions = [line.split("　")[1] for line in log.splitlines() if line[:1].isdigit()]
    assert actions == ["随风", "低杆", "随风", "随风", "随风"], log
    assert "归巢 8 / 目标 6" in log, log
    verify("export", inlet, 8)
    page.locator("#actualTrack").click()
    expect(page.locator("#frameText")).to_contain_text("累计 8 只归巢")
    verify("actual_replay", inlet, 8)

    page.locator("#undo").click()
    expect(page.locator("#turn")).to_have_text("第 5 / 5 拍")
    verify("undo", inlet[:-1], 8)
    page.locator("#reset").click()
    expect(page.locator("#turn")).to_have_text("第 1 / 5 拍")
    page.reload()
    expect(page.locator("#turn")).to_have_text("第 1 / 5 拍")
    verify("reload_after_explicit_restart", [], 8)
    return {"saves": records, "alternative_finish": alternate, "exported_log": log}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    root = parser.parse_args().root.resolve()
    handler = partial(QuietFiles, directory=root)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                    args=["--no-sandbox", "--disable-dev-shm-usage"],
                )
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
                report = check(page)
                assert not errors, errors
                print(json.dumps({"chromium": browser.version, **report}, ensure_ascii=False))
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
