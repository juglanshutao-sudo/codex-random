"""Exercise review regressions through the visible page. Pass v2 or v3."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import argparse
import os
import shutil

from playwright.sync_api import sync_playwright


def v2(page, root, stage):
    page.locator("#example").select_option("lecture")
    page.get_by_role("button", name="q", exact=True).click()
    page.get_by_role("button", name="p", exact=True).click()
    page.locator("#save").click()
    verdict = page.locator("#verdict").inner_text()
    assert "不是稳定模型" in verdict and "{ p }" in verdict
    page.locator("#solve").click()
    assert page.locator("#verdict").inner_text() == verdict
    assert "已保存" in page.locator("#saveState").inner_text()
    page.reload()
    assert page.locator("#verdict").inner_text() == verdict
    assert "已恢复" in page.locator("#saveState").inner_text()
    if stage == "v2":
        page.screenshot(path=root / "evidence/v2-desktop.png", full_page=True)
    print("Saved {p}, recomputed unchanged, reloaded: three identical rejected verdicts.")
    page.set_viewport_size({"width":390, "height":844})
    page.locator("#source").fill("BAD_" + "x" * 150 + ".")
    page.locator("#solve").click()
    assert "第 1 行" in page.locator("#error").inner_text()
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width == 390, width
    if stage == "v2":
        page.screenshot(path=root / "evidence/v2-mobile-error.png")
    page.locator("#source").fill("fixed.")
    page.locator("#solve").click()
    assert page.locator("#error").is_hidden() and "{ fixed }" in page.locator("#verdict").inner_text()
    print("Long invalid token: document width 390 for viewport 390. Corrected to fixed. and solved.")

def v3(page, root):
    import json

    page.locator("#source").fill((root / "examples/six-pairs.lp").read_text())
    page.locator("#solve").click()
    assert page.locator("#count").inner_text() == "64 个答案"
    picker = page.locator("#modelChoice")
    options = picker.locator("option:not(:disabled)")
    assert options.count() == 64
    actual = {tuple(json.loads(value)) for value in options.evaluate_all("opts => opts.map(o => o.value)")}
    expected = {tuple(model) for model in json.loads((root / "evidence/v3-clingo.json").read_text())["models"]}
    assert actual == expected
    picker.select_option(index=64)
    assert "是稳定模型" == page.locator("#verdict strong").inner_text()
    assert "M64" in picker.locator("option:checked").inner_text()
    page.locator("#source").focus()
    page.keyboard.press("Tab")
    assert page.locator("#solve").evaluate("e=>e === document.activeElement")
    page.keyboard.press("Tab")
    assert page.locator("#jump").evaluate("e=>e === document.activeElement")
    page.keyboard.press("Enter")
    assert page.locator("#trialTitle").evaluate("e=>e === document.activeElement")
    y = page.locator("#trialTitle").evaluate("e=>e.getBoundingClientRect().top")
    offset = page.locator("#trialTitle").evaluate("e=>e.getBoundingClientRect().top + scrollY")
    assert 0 <= y < 80 and offset < 1200
    print(f"64/64 picker choices exactly match clingo. M64 stable. Phone heading offset {offset:.0f}px (V1 4004px).")
    print(f"Keyboard editor → Tab → compute → Tab → candidate link → Enter: heading at {y:.0f}px in viewport.")
    page.screenshot(path=root / "evidence/v3-mobile-candidate.png")
    page.keyboard.press("Tab")
    first = page.locator("#atoms button").first
    assert first.evaluate("e => e === document.activeElement")
    page.keyboard.press("Space")
    assert page.locator("#verdict strong").inner_text() == "不是稳定模型"
    assert page.locator("#modelChoice").input_value() == ""
    # Select the first option after investigating an arbitrary non-model.
    picker.select_option(index=1)
    assert "是稳定模型" == page.locator("#verdict strong").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.locator("#example").select_option("lecture")
    page.get_by_role("button",name="q",exact=True).click()
    assert "不满足" in page.locator("#trace").inner_text()
    page.get_by_role("button",name="p",exact=True).click()
    assert "真子模型" in page.locator("#trace").inner_text() and "∅ ⊊ { p }" in page.locator("#trace").inner_text()
    page.set_viewport_size({"width":1440,"height":1040})
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=root / "evidence/v3-desktop-proof.png",full_page=True)
    page.locator("#source").fill("R: a.\nC: :- a.")
    page.locator("#solve").click()
    page.get_by_role("button",name="a",exact=True).click()
    assert "触发无头约束" in page.locator("#trace").inner_text()
    print("Rejected arbitrary set, returned to M1; checked non-model, proper reduct submodel and violated constraint in browser.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["v2","v3"])
    stage = parser.parse_args().stage
    root = Path(__file__).resolve().parent
    handler = partial(SimpleHTTPRequestHandler, directory=root)
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or shutil.which("chromium"),args=["--no-sandbox"])
        page = browser.new_page(viewport={"width":1440,"height":1040})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
        print(stage,"Chromium",browser.version)
        v2(page,root,stage)
        if stage == "v3":
            v3(page,root)
        assert not errors, errors
        browser.close()
