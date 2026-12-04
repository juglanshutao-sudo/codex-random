"""Cross-tab save regression tests. Run with Python 3, Playwright, and Chromium."""
import argparse
import asyncio
import json
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.async_api import async_playwright, expect


SAVE_KEY = "oven-tide.records.v1"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


async def new_page(context, origin):
    page = await context.new_page()
    await page.goto(origin)
    await expect(page.locator("#title")).not_to_be_empty()
    return page


async def storage(page):
    await expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
    return await page.evaluate("key => JSON.parse(localStorage.getItem(key))", SAVE_KEY)


async def view(page):
    await expect(page.locator("body")).not_to_have_attribute("aria-busy", "true")
    return {
        "shift": int(await page.locator("#shift").input_value()),
        "time": await page.locator("#time").inner_text(),
        "racks": await page.locator("#racks").inner_text(),
        "log": await page.locator("#log").inner_text(),
        "notice": await page.locator("#saveNote").inner_text(),
    }


async def select_shift(page, shift):
    await page.locator("#shift").select_option(str(shift))
    await expect(page.locator("#folio")).to_have_text(f"SHIFT 0{shift + 1} / 03")


async def action(page, name):
    await page.locator(f'[data-action="{name}"]').click()


async def at_time(page, expected):
    await expect(page.locator("#time")).to_have_text(expected)


async def paths(page):
    return (await storage(page))["paths"]


async def export_actions(page):
    await page.locator("#records").click()
    async with page.expect_download() as download:
        await page.locator("#exportReplay").click()
    file = await (await download.value).path()
    await page.locator("#closeArchive").click()
    return json.loads(file.read_text(encoding="utf-8"))["actions"]


async def import_preview(page, shift, actions):
    await page.locator("#records").click()
    recording = {"format": "oven-tide", "version": 1, "id": shift, "actions": actions}
    await page.locator("#importReplay").set_input_files({
        "name": "shift.json",
        "mimeType": "application/json",
        "buffer": json.dumps(recording).encode(),
    })
    await expect(page.locator("#fileFeedback")).to_contain_text("已打开 shift.json")
    for _ in actions:
        await page.locator("#nextStep").click()


async def confirm(page, label):
    await page.get_by_role("dialog").get_by_role("button", name=label, exact=True).click()


def equal(actual, expected, description):
    if actual != expected:
        raise AssertionError(f"{description}: expected {expected!r}; got {actual!r}")


async def navigation(context, origin, evidence):
    a = await new_page(context, origin)
    b = await new_page(context, origin)
    control = a.locator('[data-action="load:0"]')
    if a.viewport_size["width"] < 500:
        await control.tap()
        equal(await a.evaluate("document.documentElement.scrollWidth <= innerWidth"), True,
              "narrow viewport fits without horizontal scrolling")
    else:
        await control.click()
    await at_time(a, "06:05")
    before = await storage(a)
    equal(before["paths"], [["load:0"], [], []], "A saved its first turn")
    evidence["A_after_load"] = await view(a)
    evidence["B_before_navigation"] = await view(b)
    evidence["save_before_navigation"] = before
    await select_shift(b, 1)
    after = await storage(b)
    evidence["B_after_navigation"] = await view(b)
    evidence["save_after_navigation"] = after
    c = await new_page(context, origin)
    await select_shift(c, 0)
    evidence["fresh_morning"] = await view(c)
    equal(after, before, "B only changed shifts; shared v1 record must survive")
    await at_time(c, "06:05")
    await expect(c.locator("#racks")).to_contain_text("盐卷")


async def interleaved(context, origin, evidence):
    a = await new_page(context, origin)
    b = await new_page(context, origin)
    await select_shift(b, 1)
    await action(a, "load:0")
    await at_time(a, "06:05")
    await action(b, "load:0")
    await at_time(b, "07:25")
    await action(a, "heat:200")
    await at_time(a, "06:10")
    await action(b, "wait")
    await at_time(b, "07:30")
    expected = [["load:0", "heat:200"], ["load:0", "wait"], []]
    evidence["shared_paths"] = await paths(b)
    c = await new_page(context, origin)
    for shift in (0, 1):
        await select_shift(c, shift)
        evidence[f"fresh_shift_{shift}"] = await view(c)
        evidence[f"export_shift_{shift}"] = await export_actions(c)
    equal(evidence["shared_paths"], expected, "A/B/A/B writes preserve both shifts")
    for shift, time in [(0, "06:10"), (1, "07:30")]:
        equal(evidence[f"fresh_shift_{shift}"]["time"], time, "fresh tab clock")
        equal(evidence[f"export_shift_{shift}"], expected[shift], "fresh tab export")
    # This is A's very first navigation. B most recently saved a different shift.
    await a.reload()
    await at_time(a, "06:10")
    evidence["first_tab_reloaded_without_choosing_shift"] = await view(a)
    await select_shift(a, 1)
    await at_time(a, "07:30")
    await select_shift(a, 0)
    await asyncio.gather(a.reload(), b.reload())
    await at_time(a, "06:10")
    await at_time(b, "07:30")
    evidence["A_reloaded"], evidence["B_reloaded"] = await asyncio.gather(view(a), view(b))


async def simultaneous(context, origin, evidence):
    a = await new_page(context, origin)
    b = await new_page(context, origin)
    await select_shift(b, 1)
    evidence["web_locks_available"] = await a.evaluate("Boolean(navigator.locks)")
    for i in range(1, 4):
        await asyncio.gather(action(a, "wait"), action(b, "wait"))
        await asyncio.gather(at_time(a, f"06:{5 * i:02d}"), at_time(b, f"07:{20 + 5 * i:02d}"))
        # Confirm persistence independently of both writer tabs' local storage caches.
        writer_views = await asyncio.gather(paths(a), paths(b))
        fresh = await new_page(context, origin)
        persisted = await paths(fresh)
        evidence[f"concurrent_round_{i}"] = {"writer_tabs": writer_views, "fresh_tab": persisted}
        await fresh.close()
        equal(persisted, [["wait"] * i, ["wait"] * i, []],
              "a fresh tab sees both concurrently saved shifts")


async def stale_action(context, origin, evidence):
    a = await new_page(context, origin)
    b = await new_page(context, origin)
    await action(a, "load:0")
    await at_time(a, "06:05")
    await at_time(b, "06:00")
    await action(b, "wait")
    await at_time(b, "06:05")
    evidence["B_after_stale_click"] = await view(b)
    evidence["shared_paths"] = await paths(b)
    equal(evidence["shared_paths"], [["load:0"], [], []], "reject stale wait")
    await expect(b.locator("#racks")).to_contain_text("盐卷")
    await expect(b.locator("#saveNote")).not_to_be_empty()
    await action(b, "wait")
    await at_time(b, "06:10")
    equal(await paths(b), [["load:0", "wait"], [], []], "fresh retry advances exactly once")


async def stale_undo(context, origin, evidence):
    a = await new_page(context, origin)
    await action(a, "wait")
    await at_time(a, "06:05")
    b = await new_page(context, origin)
    await a.locator("#undo").click()
    await at_time(a, "06:00")
    await action(a, "load:0")
    await at_time(a, "06:05")
    await b.locator("#undo").click()
    evidence["B_after_stale_undo"] = await view(b)
    evidence["shared_paths"] = await paths(b)
    equal(evidence["shared_paths"], [["load:0"], [], []],
          "reject stale undo even when latest path has the same length")
    await expect(b.locator("#racks")).to_contain_text("盐卷")
    await expect(b.locator("#saveNote")).not_to_be_empty()


async def targeted_edits(context, origin, evidence):
    a = await new_page(context, origin)
    b = await new_page(context, origin)
    await select_shift(b, 1)
    await action(a, "load:0")
    await at_time(a, "06:05")
    await action(a, "wait")
    await at_time(a, "06:10")
    await action(b, "load:0")
    await at_time(b, "07:25")
    await a.locator("#undo").click()
    await at_time(a, "06:05")
    evidence["after_undo"] = await paths(a)
    equal(evidence["after_undo"], [["load:0"], ["load:0"], []], "undo changes only morning")
    await a.locator("#reset").click()
    await confirm(a, "继续本班")
    equal(await paths(a), evidence["after_undo"], "cancelled reset preserves both shifts")
    await a.locator("#reset").click()
    await action(b, "wait")
    await at_time(b, "07:30")
    await confirm(a, "重开")
    await at_time(a, "06:00")
    evidence["after_confirmed_reset"] = await paths(a)
    equal(evidence["after_confirmed_reset"], [[], ["load:0", "wait"], []],
          "confirmed reset preserves intervening edits to market")


async def stale_reset(context, origin, evidence):
    a = await new_page(context, origin)
    await action(a, "load:0")
    await at_time(a, "06:05")
    b = await new_page(context, origin)
    await b.locator("#reset").click()
    await action(a, "load:1")
    await at_time(a, "06:10")
    await confirm(b, "重开")
    evidence["shared_paths"] = await paths(b)
    equal(evidence["shared_paths"], [["load:0", "load:1"], [], []],
          "stale reset confirmation preserves newer progress")
    await at_time(b, "06:10")
    await expect(b.locator("#saveNote")).not_to_be_empty()
    evidence["B_after_confirmation"] = await view(b)


async def branch(context, origin, evidence):
    a = await new_page(context, origin)
    await action(a, "load:0")
    await at_time(a, "06:05")
    b = await new_page(context, origin)
    await select_shift(b, 1)
    await action(b, "load:0")
    await at_time(b, "07:25")
    before = await storage(b)
    # Establish the market board this player observed, then import from the morning UI.
    await select_shift(a, 1)
    await at_time(a, "07:25")
    await select_shift(a, 0)
    await at_time(a, "06:05")
    imported = ["wait", "heat:180", "wait"]
    await import_preview(a, 1, imported)
    await a.locator("#backStep").click()
    await expect(a.locator("#position")).to_have_text("2 / 3 轮")
    await a.locator("#branch").click()
    await confirm(a, "返回回放")
    equal(await storage(a), before, "preview and declined branch preserve the complete save")
    await a.locator("#closeArchive").click()
    await at_time(a, "06:05")
    equal(await storage(a), before, "closing preview preserves the complete save")
    await import_preview(a, 1, imported)
    await a.locator("#backStep").click()
    await a.locator("#branch").click()
    await select_shift(b, 2)
    await action(b, "load:0")
    await at_time(b, "15:35")
    evidence["before_confirm"] = await paths(b)
    await confirm(a, "确认接班")
    await at_time(a, "07:30")
    evidence["after_confirm"] = await paths(a)
    equal(evidence["after_confirm"], [["load:0"], imported[:2], ["load:0"]],
          "confirmed import replaces only the selected prefix in its target shift")
    await a.reload()
    await at_time(a, "07:30")
    equal(await export_actions(a), imported[:2], "accepted import survives reload")


async def stale_branch(context, origin, evidence):
    a = await new_page(context, origin)
    await action(a, "load:0")
    await at_time(a, "06:05")
    b = await new_page(context, origin)
    await import_preview(b, 0, ["heat:200"])
    await b.locator("#branch").click()
    await action(a, "load:1")
    await at_time(a, "06:10")
    await confirm(b, "确认接班")
    evidence["shared_paths"] = await paths(b)
    equal(evidence["shared_paths"], [["load:0", "load:1"], [], []],
          "confirmation rejects an import that would replace a newer edit")
    await at_time(b, "06:10")
    await expect(b.locator("#saveNote")).not_to_be_empty()
    evidence["B_after_confirmation"] = await view(b)


async def legacy(context, origin, evidence):
    fixture = {"v": 1, "id": 2, "paths": [["load:0", "wait"], ["heat:180"], ["load:0"]]}
    seed = await new_page(context, origin)
    await seed.evaluate("([key, value]) => localStorage.setItem(key, JSON.stringify(value))",
                        [SAVE_KEY, fixture])
    await seed.close()
    a = await new_page(context, origin)
    await at_time(a, "15:35")
    evidence["fresh_legacy_view"] = await view(a)
    await select_shift(a, 1)
    await at_time(a, "07:25")
    await a.reload()
    await at_time(a, "07:25")
    b = await new_page(context, origin)
    await at_time(b, "15:35")
    equal(await storage(b), fixture, "navigation and refresh preserve exact legacy save")
    await action(a, "wait")
    await at_time(a, "07:30")
    evidence["after_edit"] = await storage(a)
    saved = evidence["after_edit"]
    equal(set(saved), {"v", "id", "paths"}, "public v1 record keys")
    equal(saved["v"], 1, "legacy record stays on version 1")
    equal(saved["paths"], [["load:0", "wait"], ["heat:180", "wait"], ["load:0"]],
          "legacy paths still work after edit")


CASES = {
    "navigation-desktop": (navigation, 1280),
    "navigation-mobile": (navigation, 390),
    "interleaved": (interleaved, 1280),
    "simultaneous": (simultaneous, 1280),
    "stale-action": (stale_action, 1280),
    "stale-undo-equal-length": (stale_undo, 1280),
    "undo-reset": (targeted_edits, 1280),
    "stale-reset-confirmation": (stale_reset, 1280),
    "import-preview-cancel-confirm": (branch, 390),
    "stale-import-confirmation": (stale_branch, 1280),
    "legacy-v1": (legacy, 1280),
}


async def run(root, selected):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    report = {"root": str(root), "cases": []}
    try:
        origin = f"http://127.0.0.1:{server.server_port}/"
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            report["browser"] = f"Chromium {browser.version}"
            expect.set_options(timeout=3000)
            for name in selected:
                scenario, width = CASES[name]
                context = await browser.new_context(
                    viewport={"width": width, "height": 844}, has_touch=width < 500,
                    is_mobile=width < 500, reduced_motion="reduce",
                )
                context.set_default_timeout(4000)
                errors = []
                context.on("weberror", lambda error: errors.append(str(error.error)))
                case = {"name": name, "viewport_width": width, "observations": {}}
                report["cases"].append(case)
                try:
                    await scenario(context, origin, case["observations"])
                    equal(errors, [], "page errors")
                    case["status"] = "PASS"
                except Exception as error:
                    case.update(status="FAIL", error=f"{type(error).__name__}: {error}")
                finally:
                    await context.close()
                print(name, case["status"], case.get("error", ""), flush=True)
            await browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True, help="JSON report path")
    parser.add_argument("--case", action="append", choices=CASES, help="run only this case (repeatable)")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "index.html").is_file():
        parser.error(f"No index.html under {root}")
    report = asyncio.run(run(root, args.case or CASES))
    report["passed"] = all(case["status"] == "PASS" for case in report["cases"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
