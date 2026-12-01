"""Exercise the complete campaign with real controls; test state recovery and replay."""
import json
from playwright.sync_api import sync_playwright
import struct
from host import ROOT, host

routes = json.loads((ROOT/"examples/optimal-routes.json").read_text())
with host() as url, sync_playwright() as runner:
    browser = runner.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    context = browser.new_context(viewport={"width":1280,"height":800})
    page = context.new_page()
    errors = []
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(url)
    def click(selector):
        page.locator(selector).click()
    def path_click(action):
        if isinstance(action,int): click(f'[data-order="{action}"]')
        else: click(f'[data-move="{action}"]')
    def text(selector):
        return page.locator(selector).inner_text()
    def check_replay(kind,length):
        page.get_by_role("button",name=kind+" replay",exact=True).click()
        assert not page.get_by_role("button",name="← Back").is_enabled()
        for _ in range(length):
            page.get_by_role("button",name="Next step →").click()
        assert not page.get_by_role("button",name="Next step →").is_enabled()
        assert page.locator(".replay-caption").text_content().endswith(f"{length} / {length}")
        page.get_by_role("button",name="← Back").click()
        page.get_by_role("button",name="Close dialog").click()
    click("#guide")
    assert "Any" in text("#dialogBody")
    page.keyboard.press("Escape")
    click("#ledger")
    assert page.locator(".ledger-row:disabled").count()==7
    click("#close")
    page.keyboard.press("s")
    assert "1 / 5" in text("#steps")
    page.keyboard.press("z")
    assert "0 / 5" in text("#steps")
    for _ in range(4): path_click("L")
    click("#hint");assert "Undo 3 steps" in text("#notice"),text("#notice")
    path_click("L")
    assert "Step limit reached" in text("#outcome")
    assert page.locator("[data-move]:enabled").count()==0
    click("#hint");assert "0 remain" in text("#notice") and "Undo" in text("#notice")
    click("#undo")
    assert page.locator("[data-move]:enabled").count()==3
    click("#restart")
    assert text("#steps")=="0 / 5"
    path_click(0)
    page.reload()
    assert text("#orderCount")=="1 / 2 printed" and text("#steps")=="1 / 5"
    page.screenshot(path=ROOT/"evidence"/"after-inking.png",full_page=True)
    click("#undo")
    click("#hint")
    assert "ink row 1" in text("#notice").lower()
    # Deliberately complete commission 1 two steps over optimum.
    path_click("L");path_click("R")
    for i,r in enumerate(routes):
        assert text("#plateTitle")==r["title"]
        for action in r["solution"]: path_click(action)
        if i==0:
            assert "Commission complete" in text("#outcome")
            check_replay("Best",5)
            check_replay("Optimal",3)
            click("#restart")
            for action in r["solution"]: path_click(action)
        assert "Perfect impression" in text("#outcome")
        if i in (0,3,7):
            page.get_by_role("button",name="Pull proof").click()
            image=page.locator(".proof-sheet")
            caption = image.get_attribute("aria-label")
            assert caption.startswith(r["title"]+" proof.") and caption.count("Row ")==len(r["orders"])
            with page.expect_download() as download:
                page.get_by_role("button",name="Download proof PNG").click()
            item=download.value
            assert item.suggested_filename==f"counterseal-proof-{i+1:02}.png"
            raw=item.path().read_bytes()
            assert raw.startswith(b"\x89PNG") and struct.unpack(">II",raw[16:24])==(760,330+len(r["orders"])*105)
            if i==7: (ROOT/"examples"/"masters-proof.png").write_bytes(raw)
            click("#close")
        if i==len(routes)-1:
            page.get_by_role("button",name="Finish edition").click()
            assert "8 of 8 perfect" in text("#dialogBody")
            page.screenshot(path=ROOT/"evidence"/"edition-complete.png",full_page=True)
            click("#close")
        else:
            page.get_by_role("button",name="Next commission").click()
        print("Printed",i+1,r["title"])
    page.close()
    page=context.new_page()
    page.goto(url);click("#ledger")
    assert page.locator(".ledger-row:disabled").count()==0
    assert sum("perfect" in s for s in page.locator(".ledger-row span").all_text_contents())==8
    click("#close")
    page.set_viewport_size({"width":320,"height":640})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("localStorage.setItem('counterseal.workshop.v1','{broken')")
    page.reload()
    assert text("#plateTitle")=="First impression"
    assert "fresh press" in text("#notice")
    assert not errors,errors
    context.close()
    private=browser.new_context()
    private.add_init_script("Storage.prototype.setItem=()=>{throw new Error('storage unavailable')}")
    page=private.new_page();page.goto(url)
    assert "Session only" in text("#saved")
    path_click(0)
    assert text("#steps")=="1 / 5"
    browser.close()
print("Keyboard, budget exhaustion and recovery, reload, ledger, best/optimal replay, budget-aware recovery hints and proof PNGs, campaign ending, corrupted/unavailable storage, 320px layout: passed.")
