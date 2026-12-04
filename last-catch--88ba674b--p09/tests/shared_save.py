"""Exercise same-origin tabs, real pagehide, save recovery and portable replays in Chromium."""
import argparse
import functools
import hashlib
import http.server
import json
import shutil
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
KEY = "the-last-catch.v1"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def opened(context, url):
    page = context.new_page()
    page.goto(url)
    expect(page.locator("#timing")).to_contain_text("逐拍")
    return page


def raw(page):
    return page.evaluate("(key) => localStorage.getItem(key)", KEY)


def summary(value):
    data = json.loads(value) if value else {}
    return {k: data.get(k) for k in ("phase", "tick", "paused", "windows", "drops")} | {
        "history": len(data.get("history", [])),
        "programme": len(data.get("programme", [])),
    }


def click(page, name):
    page.locator("#" + name).click()


def beats(page, n):
    for _ in range(n):
        page.keyboard.press("ArrowRight")


def same(before, after, description):
    assert after == before, description


def idle_close(context, url, log):
    a, b = opened(context, url), opened(context, url)
    assert raw(a) is None
    click(a, "mainAction")
    click(a, "mainAction")
    before = raw(a)
    assert summary(before)["windows"] == [[0, 98]]
    b.close()
    fresh = opened(context, url)
    after = raw(fresh)
    log.update(before=summary(before), after_stale_close=summary(after),
               fresh_action=fresh.locator("#mainAction").inner_text().splitlines()[0])
    same(before, after, "untouched tab B replaced the recording on close")
    expect(fresh.locator("#mainAction")).to_contain_text("继续排练")
    fresh.reload()
    expect(fresh.locator("#phase")).to_have_text("暂停")
    same(before, raw(fresh), "a just-restored tab persisted its local pause on reload")
    click(fresh, "mainAction")
    beats(fresh, 1)
    click(fresh, "pause")
    checkpoint = raw(fresh)
    fresh.reload()
    expect(fresh.locator("#mainAction")).to_contain_text("继续排练")
    same(checkpoint, raw(fresh), "explicit pause lost a tick or gesture")
    click(fresh, "mainAction")
    beats(fresh, 1)
    a.close()
    continued = summary(raw(fresh))
    assert (continued["phase"], continued["tick"], continued["windows"]) == ("record", 120, [[0, 98]])
    log.update(continued=continued)


def queued_notification(context, url, log):
    a = opened(context, url)
    with a.expect_popup() as child:
        a.evaluate("window.open(location.href, '_blank'); void 0")
    b = child.value
    expect(b.locator("#mainAction")).to_contain_text("开始排练")
    # Keep the two same-origin windows in one click task. A saves real game
    # actions before B's handler runs; neither window can receive events yet.
    b.locator("#mainAction").evaluate("""button => {
        button.addEventListener('click', () => {
            const game = window.opener.document;
            game.getElementById('mainAction').click();
            game.getElementById('mainAction').click();
            window.beforeStaleWrite = localStorage.getItem('the-last-catch.v1');
        }, {capture: true, once: true});
    }""")
    click(b, "mainAction")
    before = b.evaluate("window.beforeStaleWrite")
    after = raw(a)
    log.update(before=summary(before), after_stale_input=summary(after))
    assert summary(before)["windows"] == [[0, 98]]
    same(before, after, "stale input replaced an edit saved before storage event delivery")
    expect(b.locator("#mainAction")).to_contain_text("继续排练")


def finish_show(page):
    for act, (arms, drops) in enumerate([([4], [3]), ([5], [4]), ([4, 11], [3, 11]), ([3], [2, 10])]):
        click(page, "mainAction")
        for actions, record in [(arms, True), (drops, False)]:
            last = 0
            for beat in actions:
                beats(page, beat-last)
                click(page, "mainAction")
                last = beat
            if record:
                click(page, "seal")
                click(page, "mainAction")
        for _ in range(20):
            if not page.locator("#forward").count():
                break
            beats(page, 1)
        assert summary(raw(page))["phase"] == ("curtain" if act == 3 else "won")
        if act < 3:
            click(page, "mainAction")


def load_tape(page, contents):
    click(page, "archive")
    page.locator("#tapeFile").set_input_files({
        "name": "show.json", "mimeType": "application/json", "buffer": contents})
    expect(page.locator("#instruction")).to_have_text("重播两条动作轨")


def download(page, name):
    with page.expect_download() as event:
        page.get_by_role("button", name=name, exact=True).click()
    return json.loads(Path(event.value.path()).read_bytes())


def show_and_replay(context, url, log):
    a, b, idle = [opened(context, url) for _ in range(3)]
    load_tape(b, (ROOT / "examples/four-acts.json").read_bytes())
    finish_show(a)
    before = raw(a)
    complete = json.loads(before)
    assert len(complete["history"]) == len(complete["programme"]) == 4
    click(b, "pause")
    expect(b.locator("#phase")).to_have_text("暂停")
    click(b, "mainAction")
    beats(b, 1)
    after_step = raw(a)
    b.close()
    idle.close()
    fresh = opened(context, url)
    after_close = raw(fresh)
    log.update(before=summary(before), after_replay_step=summary(after_step),
               after_close=summary(after_close))
    same(before, after_step, "stepping a replay wrote over the recorded show")
    same(before, after_close, "closing another tab wrote over the recorded show")
    fresh.reload()
    expect(fresh.locator("#instruction")).to_contain_text("谢幕")
    click(fresh, "archive")
    last = download(fresh, "导出最近一场")
    show = download(fresh, "导出四幕")
    expected = [{k: r[k] for k in ("act", "windows", "drops")} for r in complete["programme"]]
    assert show["records"] == expected and last["records"] == expected[-1:]
    fresh.keyboard.press("Escape")
    load_tape(fresh, json.dumps(show).encode())
    for _ in range(100):
        if fresh.locator("#instruction").inner_text() == "回放完成":
            break
        beats(fresh, 1)
    expect(fresh.locator("#explain")).to_have_text("成功 4 / 4 幕。")
    click(fresh, "mainAction")
    same(before, raw(fresh), "playing an exported show changed campaign progress")
    log.update(exported_last_act=last["records"][0]["act"] + 1,
               exported_acts=[r["act"] + 1 for r in expected], imported_replay="4/4")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    file = (ROOT / "game.js").read_bytes()
    result = {"game_blob": hashlib.sha1(b"blob " + str(len(file)).encode() + b"\0" + file).hexdigest(),
              "reduced_motion": True, "cases": {}}
    handler = functools.partial(QuietHandler, directory=ROOT)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/index.html"
        with pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"]) as browser:
            result["chromium"] = browser.version
            for case in (idle_close, queued_notification, show_and_replay):
                ctx = browser.new_context(reduced_motion="reduce")
                case_log = result["cases"][case.__name__] = {}
                errors = []
                ctx.on("page", lambda p: p.on("pageerror", lambda exc: errors.append(str(exc))))
                try:
                    print("Testing", case.__name__, flush=True)
                    case(ctx, url, case_log)
                    assert not errors, str(errors)
                    case_log["result"] = "pass"
                except AssertionError as exc:
                    case_log.update(result="fail", reason=str(exc))
                finally:
                    ctx.close()
        server.shutdown()
    report = json.dumps(result, ensure_ascii=False, indent=2)
    print(report)
    if args.output:
        args.output.write_text(report+"\n", encoding="utf-8")
    return int(any(c["result"] != "pass" for c in result["cases"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
