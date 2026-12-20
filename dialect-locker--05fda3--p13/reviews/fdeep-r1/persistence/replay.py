"""Run independent P13 persistence checks. Requires Playwright Python and Chromium."""
import argparse
import json
import shutil
from contextlib import contextmanager
from datetime import datetime, timezone
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("baseline", type=Path)
parser.add_argument("revision", type=Path)
parser.add_argument("--baseline-commit", default="2cb25abb990d5c673b575d37a2c48078cc350a00")
parser.add_argument("--revision-commit", default="76d108302e1b66827f65bfb9fe8eb9807a040827")
parser.add_argument("--only-reset", action="store_true", help="Only exercise old-tab reset and archive indicators")
parser.add_argument("--chromium", default=shutil.which("chromium"))
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
builds = {"baseline": args.baseline.resolve(), "revision": args.revision.resolve()}
commits = {"baseline": args.baseline_commit, "revision": args.revision_commit}
log_file = (args.output / "raw.jsonl").open("w", encoding="utf-8")
results = []
version = scenario = None
storage_name = "dialect-locker-v1"


origin = "http://p13-persistence.test"


def serve(route):
    parsed = urlparse(route.request.url)
    parts = parsed.path.strip("/").split("/")
    if parsed.netloc != "p13-persistence.test" or parts[0] not in builds or ".." in parts:
        return route.abort()
    file = builds[parts[0]].joinpath(*parts[1:])
    if not file.is_file():
        return route.fulfill(status=404, body="")
    route.fulfill(path=str(file), content_type=mimetypes.guess_type(str(file))[0])


def emit(kind, **data):
    row = dict(time=datetime.now(timezone.utc).isoformat(), build=version,
               scenario=scenario, event=kind, **data)
    print(json.dumps(row, ensure_ascii=False), file=log_file, flush=True)


def check(test, actual, expected):
    ok = actual == expected
    results.append((version, scenario, test, ok))
    emit("check", test=test, actual=actual, expected=expected, ok=ok)


def goto(ctx, build=None):
    p = ctx.new_page()
    p.on("pageerror", lambda err: emit("page-error", error=str(err)))
    p.goto(f"{origin}/{build or version}/index.html")
    return p


def click(p, key, val):
    p.locator(f'[data-{key}="{val}"]').click()
    emit("click", tab=id(p), control={key: val})


def word(p, value):
    p.locator("#word").fill(value)
    emit("input", tab=id(p), value=value)


def ui(p):
    return p.evaluate("""() => ({
      file: document.querySelector('[data-file][aria-current=page]').dataset.file,
      heading: document.querySelector('.task h3').textContent,
      progress: document.querySelector('#progress').textContent,
      badges: [...document.querySelectorAll('[data-file] em')].map(e=>e.parentElement.dataset.file),
      chosen: [...document.querySelectorAll('[aria-pressed=true]')].map(e=>Object.values(e.dataset)[0]),
      word: document.querySelector('#word')?.value ?? null,
      opened: [...document.querySelectorAll('.opened-card strong')].map(e=>e.textContent),
      proof: document.querySelector('.proof-receipt h4')?.textContent ?? null
    })""")


def raw(p):
    data = p.evaluate("Object.fromEntries(Object.entries(localStorage))")
    return {k: json.loads(v) for k, v in sorted(data.items()) if k.startswith(storage_name)}


def stored(p, case):
    data = raw(p)
    return data.get(storage_name + ":case:" + case, data.get(storage_name, {}).get("pages", {}).get(case))


def checkpoint(p, title):
    emit("observation", title=title, ui=ui(p), real_storage=raw(p))


def shot(p, name):
    p.locator("#work").screenshot(path=str(args.output / f"{version}-{name}.png"))


def advance(p, case):
    click(p, "file", case)
    click(p, "choice", "u" if case == "weight" else "i")
    click(p, "act", "rule")
    for r in {"key": ["pum"], "weight": ["sun", "zun"], "shuttle": ["kim", "gim"]}[case]:
        click(p, "root", r)
    click(p, "act", "roots")
    if case == "shuttle":
        click(p, "witness", 0)
        click(p, "witness", 1)
        click(p, "root", "gim")
        click(p, "act", "roots")
    assert p.locator("#word").is_visible()


def proof(p, value):
    word(p, value)
    p.locator("#prediction button").click()
    emit("submit seal", tab=id(p), value=value)


def archive(p, case):
    advance(p, case)
    proof(p, "pum" if case == "key" else "sun")
    for card in {"key": ["r2", "p1"], "weight": ["r3", "r5"]}[case]:
        click(p, "evidence", card)
    click(p, "act", "certify")
    assert p.locator(".proof-receipt").is_visible()


@contextmanager
def test(browser, title):
    global scenario
    scenario = title
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    ctx.route("**/*", serve)
    try:
        yield ctx
    finally:
        ctx.close()


def run_reset(browser):
    with test(browser, "stale_reset") as ctx:
        p = goto(ctx)
        archive(p, "key")
        old = goto(ctx)
        archive(p, "weight")
        before_c = stored(p, "weight")
        checkpoint(p, "A and C archived before reset")
        click(old, "act", "reset")
        checkpoint(old, "old A page reopens its own archive")
        check("A page shows correct archive count immediately after reset", ui(old)["progress"], "已归档 1 / 3")
        check("A page shows C badge immediately after reset", ui(old)["badges"], ["weight"])
        old.screenshot(path=str(args.output / f"{version}-reset-current-a.png"), full_page=True)
        check("A reset", (stored(old,"key") or {}).get("stage"), "condition")
        check("C full archive after reset of A", stored(old, "weight"), before_c)
        reader = goto(ctx)
        click(reader, "file", "weight")
        check("C archive remains visible", ui(reader)["proof"], "最小充分证据 · 2 张")
        check("exactly C archived", ui(reader)["badges"], ["weight"])
        shot(reader, "stale-reset")
        click(old, "file", "weight")
        checkpoint(old, "same old tab after click through to C")
        check("same tab count after opening C", ui(old)["progress"], "已归档 1 / 3")
        check("same tab badge after opening C", ui(old)["badges"], ["weight"])
        old.screenshot(path=str(args.output / f"{version}-reset-after-switch.png"), full_page=True)


def run(browser):
    with test(browser, "stale_navigation") as ctx:
        new, old = goto(ctx), goto(ctx)
        archive(new, "key")
        before = stored(new, "key")
        checkpoint(new, "A archived in first tab")
        click(old, "file", "shuttle")
        checkpoint(old, "stale second tab navigates B")
        check("A after idle tab browses B", stored(old, "key"), before)
        check("B navigation shows A's badge", ui(old)["badges"], ["key"])
        actual = goto(ctx)
        click(actual, "file", "key")
        check("fresh A receipt", ui(actual)["proof"], "最小充分证据 · 2 张")
        shot(actual, "stale-navigation")
    with test(browser, "interleaved_drafts") as ctx:
        a, b = goto(ctx), goto(ctx)
        advance(a, "key")
        word(a, "first")
        advance(b, "shuttle")
        word(b, "weft")
        before_b = stored(b, "shuttle")
        check("A word after B records two slips and draft", (stored(b,"key") or {}).get("word"), "first")
        word(a, "second")
        checkpoint(a, "after return input in original A tab")
        check("B full record after later A input", stored(a, "shuttle"), before_b)
        click(b, "file", "weight")
        click(b, "choice", "a")
        checkpoint(b, "after writing independent C choice")
        for case, key, expected in [("key","word","second"), ("shuttle","opened",[0,1]), ("shuttle","word","weft"), ("weight","choice","a")]:
            check(f"{case}.{key} after C input", (stored(b,case) or {}).get(key), expected)
        a.reload()
        click(a, "file", "key")
        check("refreshed A input", ui(a)["word"], "second")
        click(a, "file", "shuttle")
        check("refreshed B input", ui(a)["word"], "weft")
        check("refreshed B stored opened slips", (stored(a, "shuttle") or {}).get("opened"), [0, 1])
    run_reset(browser)
    with test(browser, "readable_storage_write_failure") as ctx:
        p = goto(ctx)
        advance(p, "shuttle")
        word(p, "ink")
        p.reload()
        checkpoint(p, "confirmed readable pre-existing B draft")
        check("before disabling writes", ui(p)["word"], "ink")
        p.evaluate("""() => {
           window.originalSet = Storage.prototype.setItem;
           window.failedKeys = [];
           Storage.prototype.setItem = function(key) {
             window.failedKeys.push(key);
             throw new DOMException('readable store is full','QuotaExceededError');
           };
        }""")
        word(p, "reed")
        click(p, "file", "weight")
        click(p, "choice", "iu")
        click(p, "file", "shuttle")
        checkpoint(p, "B reopened while localStorage reads succeed and writes throw")
        emit("failed-writes", keys=p.evaluate("window.failedKeys"))
        check("quota exception exercised", len(p.evaluate("window.failedKeys")) > 0, True)
        check("B unsaved draft still in DOM", ui(p)["word"], "reed")
        check("persisted B unaffected", (stored(p,"shuttle") or {}).get("word"), "ink")
        shot(p, "readable-storage-write-failure")
        click(p, "file", "weight")
        check("C unsaved selection kept", ui(p)["chosen"], ["iu"])
        click(p, "file", "shuttle")
        p.evaluate("() => { Storage.prototype.setItem = window.originalSet; }")
        word(p, "reedx")
        p.reload()
        check("saving resumes after next edit and reload", ui(p)["word"], "reedx")
    with test(browser, "legacy_upgrade") as ctx:
        p = goto(ctx, "baseline")
        archive(p, "key")
        advance(p, "weight")
        proof(p, "sun")
        click(p, "evidence", "r3")
        advance(p, "shuttle")
        word(p, "oldink")
        previous = raw(p)[storage_name]["pages"]
        checkpoint(p, "baseline produced A archive, C incomplete evidence, B two slips and draft")
        p.goto(f"{origin}/{version}/index.html")
        check("initial last file B after load", ui(p)["file"], "shuttle")
        check("imported B text", ui(p)["word"], "oldink")
        check("imported B stored opened slips", (stored(p, "shuttle") or {}).get("opened"), [0, 1])
        word(p, "newink")
        p.reload()
        check("B edit takes precedence on reload", ui(p)["word"], "newink")
        click(p, "file", "weight")
        check("C kept exact partial evidence", ui(p)["chosen"], ["r3"])
        click(p, "file", "key")
        check("A kept certificate", ui(p)["proof"], "最小充分证据 · 2 张")
        check("untouched A archive exact", stored(p,"key"), previous["key"])
        check("untouched C evidence exact", stored(p,"weight"), previous["weight"])
        checkpoint(p, "upgraded data and visit-only cases")
        if version == "revision":
            check("unchanged legacy book remains readable", raw(p)[storage_name]["pages"], previous)
            check("native per-case B exists", raw(p)[storage_name+":case:shuttle"]["word"], "newink")


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=args.chromium, headless=True, args=["--no-sandbox"])
        for version in builds:
            emit("environment", chromium=b.version, commit=commits[version], viewport="1280x900", origin=origin)
            if args.only_reset:
                run_reset(b)
            else:
                run(b)
        b.close()
finally:
    log_file.close()

for v in builds:
    rows = [(case, name) for build, case, name, ok in results if build == v and not ok]
    print(f"{v}: {sum(item[0]==v for item in results)} checks, {len(rows)} failed")
    for case, name in rows:
        print(" ", case, name)
raise SystemExit(int(any(v == "revision" and not ok for v, _, _, ok in results)))
