"""Exercise real same-origin tabs. --root can point to an untouched git archive."""
import argparse
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def saved(page):
    return page.evaluate("JSON.parse(localStorage.getItem('murmuration.play.v1'))")


def travel(page, stage):
    button = page.locator("#atlas button").nth(stage)
    button.click()
    expect(button).to_have_attribute("aria-current", "true")


def advance(page, action):
    turn = page.locator("#turn")
    previous = turn.inner_text()
    page.locator("#actions button").nth(action).click()
    page.locator("#advance").click()
    expect(turn).not_to_have_text(previous)


def stale_navigation(context, url, capture=None):
    a, b = context.new_page(), context.new_page()
    a.goto(url)
    b.goto(url)
    assert saved(a) is None and saved(b) is None
    advance(a, 1)
    after_flight = saved(a)
    assert after_flight == {"stage": 0, "logs": [[1], [], []], "best": [0, 0, 0]}
    travel(b, 1)
    after_navigation = saved(b)
    c = context.new_page()
    c.goto(url)
    opened_stage = c.locator("#name").inner_text()
    travel(c, 0)
    before_reload = c.locator("#turn").inner_text()
    c.reload()
    after_reload = c.locator("#turn").inner_text()
    if capture:
        c.screenshot(path=capture)
    print(json.dumps({"after_A_high": after_flight, "after_B_map_only": after_navigation,
                      "C_opened": opened_stage, "C_returned": before_reload,
                      "C_reloaded": after_reload, "final_save": saved(c)}, ensure_ascii=False))
    assert after_navigation == {**after_flight, "stage": 1}, "map selection replaced saved flight data"
    assert opened_stage == "红砖水塔"
    assert before_reload == after_reload == "第 2 / 5 拍"
    assert saved(c) == after_flight


def other_routes_and_scores(context, url):
    a, b = context.new_page(), context.new_page()
    a.goto(url)
    b.goto(url)
    travel(a, 2)
    for action in [0, 0, 0, 0, 0, 2, 1]:
        advance(a, action)
    expect(a.locator("#tally")).to_have_text("9 / 8")
    travel(a, 0)
    advance(a, 1)
    before = saved(a)
    travel(b, 1)
    observed = saved(b)
    print(json.dumps({"before_stale_map": before, "after_stale_map": observed}))
    assert observed == {**before, "stage": 1}
    expect(b.locator("#atlas button").nth(2)).to_contain_text("✓")

    # Both pages fly their own active level while C holds the writer lock.
    # Their controls receive ordinary clicks. Only the timing of delivery is constrained.
    c = context.new_page()
    c.goto(url)
    c.evaluate("""() => new Promise(ready => {
        navigator.locks.request('murmuration.play.v1', () =>
            new Promise(release => { window.releaseWriter = release; ready(); }));
    })""")
    try:
        a.locator("#actions button").nth(2).click()
        b.locator("#actions button").nth(3).click()
        a.locator("#advance").click()
        b.locator("#advance").click()
    finally:
        c.evaluate("window.releaseWriter()")
    expect(a.locator("#turn")).to_have_text("第 3 / 5 拍")
    expect(b.locator("#turn")).to_have_text("第 2 / 6 拍")
    c.reload()
    result = saved(c)
    print(json.dumps({"after_contended_flights": result}))
    assert result == {"stage": 1, "logs": [[1, 2], [3], [0, 0, 0, 0, 0, 2, 1]], "best": [0, 0, 9]}
    expect(c.locator("#turn")).to_have_text("第 2 / 6 拍")
    b.locator("#undo").click()
    expect(b.locator("#turn")).to_have_text("第 1 / 6 拍")
    a.locator("#reset").click()
    expect(a.locator("#turn")).to_have_text("第 1 / 5 拍")
    assert saved(a) == {"stage": 1, "logs": [[], [], result["logs"][2]], "best": [0, 0, 9]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, help="save C's screen after returning to the inlet and refreshing")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietFiles, directory=args.root)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                                            args=["--no-sandbox", "--disable-dev-shm-usage"])
                print("Chromium", browser.version, "app.js SHA-256", hashlib.sha256((args.root / "app.js").read_bytes()).hexdigest())
                failures = []
                for case in (stale_navigation, other_routes_and_scores):
                    context = browser.new_context()
                    try:
                        url = f"http://127.0.0.1:{server.server_port}/"
                        if case is stale_navigation:
                            case(context, url, args.capture)
                        else:
                            case(context, url)
                        print("PASS", case.__name__)
                    except AssertionError as error:
                        print("FAIL", case.__name__, str(error))
                        failures.append(case.__name__)
                    finally:
                        context.close()
                if failures:
                    raise SystemExit(1)
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
