"""Run against the real app in same-origin Chromium tabs; optionally capture the restored reel."""
import argparse
import hashlib
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
GLYPHS = {"↑": "U", "→": "R", "↓": "D", "←": "L", "·": "W"}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def open_tab(context, url):
    page = context.new_page()
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(url)
    return page


def select(page, reel):
    page.locator("#stage").select_option(str(reel - 1))


def tape(page, track="record"):
    return "".join(GLYPHS[value] for value in page.locator(f".track.{track} .used").all_text_contents())


def expect(label, actual, wanted):
    print(f"{label}: {actual!r} (expected {wanted!r})")
    assert actual == wanted, label


def stale_switch(context, url, evidence):
    a = open_tab(context, url)
    b = open_tab(context, url)
    a.keyboard.press("ArrowUp")
    expect("A on I after Up", tape(a), "U")
    print("Storage after Up:", a.evaluate("JSON.stringify({...localStorage})"))
    select(b, 2)
    print("Storage after stale B switches to II:", b.evaluate("JSON.stringify({...localStorage})"))
    c = open_tab(context, url)
    expect("Fresh C opens selected reel", c.locator("#stage").input_value(), "1")
    select(c, 1)
    restored = tape(c)
    c.reload()
    if evidence:
        c.screenshot(path=evidence / "restored.png")
    expect("C on I before and after refresh", [restored, tape(c)], ["U", "U"])


def finish_first(page, live):
    for action in ("ArrowUp", "ArrowLeft", "ArrowLeft"):
        page.keyboard.press(action)
    page.locator("#primary").click()
    for action in live:
        page.keyboard.press({"R": "ArrowRight", "W": "."}[action])


def competing_best(context, url, evidence):
    a = open_tab(context, url)
    b = open_tab(context, url)
    finish_first(a, "RRRRRR")
    finish_first(b, "WWWRRRR")
    expect("Later seven-beat finish keeps six-beat best in B", b.locator("#phase-count").inner_text(), "最佳 6 拍")
    b.reload()
    expect("Latest take and shortest best after refresh", [tape(b, "live"), b.locator("#phase-count").inner_text()],
           ["WWWRRRR", "最佳 6 拍"])


def finished_reel(context, url, evidence):
    a = open_tab(context, url)
    b = open_tab(context, url)
    finish_first(a, "RRRRRR")
    expect("A wins reel I", a.locator("#phase-count").inner_text(), "最佳 6 拍")
    select(b, 2)
    b.keyboard.press("ArrowDown")
    c = open_tab(context, url)
    expect("Fresh C restores II", tape(c), "D")
    select(c, 1)
    c.reload()
    expect("Fresh C restores I win and best", [tape(c), tape(c, "live"), c.locator("#phase-count").inner_text()],
           ["ULL", "RRRRRR", "最佳 6 拍"])
    c.locator("#reset").click()
    c.reload()
    expect("Restart clears the tape and keeps best", [tape(c), c.locator("#phase-count").inner_text()], ["", "最佳 6 拍"])
    select(c, 2)
    expect("Restart of I preserves II", tape(c), "D")


def edit_undo_reopen(context, url, evidence):
    a = open_tab(context, url)
    b = open_tab(context, url)
    select(a, 2)
    a.keyboard.press("ArrowLeft")
    b.keyboard.press("ArrowRight")
    select(b, 2)
    expect("B enters already edited target reel", tape(b), "L")
    b.keyboard.press("ArrowDown")
    b.locator("#undo").click()
    expect("Undo restores the first take", tape(b), "L")
    a.close()
    b.close()
    c = open_tab(context, url)
    expect("Reopened II after undo", tape(c), "L")
    select(c, 1)
    c.reload()
    expect("Refresh restores unrelated I", tape(c), "R")


def legacy_save(context, url, evidence):
    page = open_tab(context, url)
    # This is a pre-upgrade public save. All multi-tab scenarios use UI input only.
    record = dict(version=1, stage=0, phase="record", record="U", live="")
    win = dict(version=1, stage=0, phase="live", record="ULL", live="RRRRRR")
    old = dict(v=1, stage=0, sessions={"0": record}, best={"0": win})
    page.evaluate("save => localStorage.setItem('relay-matinee.1', JSON.stringify(save))", old)
    page.reload()
    expect("Legacy tape and best", [tape(page), page.locator("#phase-count").inner_text()], ["U", "最佳 6 拍"])
    page.locator("#reset").click()
    select(page, 2)
    select(page, 1)
    page.reload()
    expect("Reset survives legacy fallback", [tape(page), page.locator("#phase-count").inner_text()], ["", "最佳 6 拍"])


def damaged_session(context, url, evidence):
    old = open_tab(context, url)
    writer = open_tab(context, url)
    select(writer, 2)
    writer.keyboard.press("ArrowDown")
    writer.evaluate("localStorage.setItem('relay-matinee.1.session.0', '{')")
    snapshot = "Object.fromEntries(Object.entries(localStorage))"
    before = writer.evaluate(snapshot)
    print("Damaged I fixture:", before)
    fresh = open_tab(context, url)
    opened = (fresh.locator("#stage").input_value(), tape(fresh))
    fresh.reload()
    refreshed = tape(fresh)
    if evidence:
        fresh.screenshot(path=evidence / "reel-II-refresh.png")
    select(old, 2)
    entered = tape(old)
    expect("Read and navigation preserve every stored value", old.evaluate(snapshot), before)
    expect("New tab, refresh and stale tab entering II", [opened, refreshed, entered], [("1", "D"), "D", "D"])

    select(fresh, 1)
    expect("Damaged reel has an empty take", tape(fresh), "")
    fresh.keyboard.press("ArrowUp")
    fresh.reload()
    expect("Rerecording the damaged reel restores its take", tape(fresh), "U")
    select(fresh, 2)
    expect("Repairing I preserves the original bytes of II",
           fresh.evaluate("localStorage.getItem('relay-matinee.1.session.1')"), before["relay-matinee.1.session.1"])
    fresh.keyboard.press("ArrowLeft")
    fresh.locator("#undo").click()
    fresh.reload()
    expect("Editing II, undo and refresh", tape(fresh), "D")


def damaged_best(context, url, evidence):
    page = open_tab(context, url)
    finish_first(page, "RRRRRR")
    select(page, 2)
    page.keyboard.press("ArrowDown")
    page.evaluate("localStorage.setItem('relay-matinee.1.win.0.1', '{')")
    fresh = open_tab(context, url)
    second = tape(fresh)
    select(fresh, 1)
    expect("Bad score leaves II and the valid six-beat best readable",
           [second, tape(fresh, "live"), fresh.locator("#phase-count").inner_text()],
           ["D", "RRRRRR", "最佳 6 拍"])


def damaged_legacy_session(context, url, evidence):
    page = open_tab(context, url)
    film = dict(version=1, stage=1, phase="record", record="D", live="")
    old = dict(v=1, stage=1, sessions={"0": dict(film, stage=0, record="X"), "1": film},
               best={"0": dict(version=1, stage=0, phase="live", record="ULL", live="RRRRRR")})
    page.evaluate("save => localStorage.setItem('relay-matinee.1', JSON.stringify(save))", old)
    page.reload()
    selected = page.locator("#stage").input_value()
    second = tape(page)
    select(page, 1)
    expect("Bad legacy take leaves selection, II and best I readable",
           [selected, second, page.locator("#phase-count").inner_text()], ["1", "D", "最佳 6 拍"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, help="save a screenshot of fresh tab C after refresh")
    args = parser.parse_args()
    if args.evidence:
        args.evidence.mkdir(parents=True, exist_ok=True)
    failures = []
    handler = partial(QuietHandler, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        print("Chromium", browser.version, "origin", url)
        print("app.js SHA-256", hashlib.sha256((ROOT / "app.js").read_bytes()).hexdigest())
        for scenario in (stale_switch, finished_reel, edit_undo_reopen, legacy_save, competing_best,
                         damaged_session, damaged_best, damaged_legacy_session):
            with browser.new_context() as context:
                try:
                    scenario(context, url, args.evidence)
                except AssertionError as exc:
                    failures.append(scenario.__name__)
                    print("FAIL", scenario.__name__, exc)
                else:
                    print("PASS", scenario.__name__)
        browser.close()
        server.shutdown()
    if failures:
        raise SystemExit("Failed: " + ", ".join(failures))


if __name__ == "__main__":
    main()
