"""Exercise the normal offline UI. Set STAGE to name the verification artifacts."""
import json, os, pathlib, http.server, threading, tempfile
from functools import partial
from playwright.sync_api import sync_playwright

project = pathlib.Path(__file__).resolve().parents[1]
stage = os.getenv("STAGE","v3")
out = pathlib.Path(tempfile.mkdtemp(prefix="regatta-check-"))
print("Run artifacts:", out)
server = http.server.ThreadingHTTPServer(("127.0.0.1",0),partial(http.server.SimpleHTTPRequestHandler,directory=project))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    desktop = browser.new_context(viewport={"width":1365,"height":860},accept_downloads=True)
    page = desktop.new_page()
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.screenshot(path=out/f"{stage}-desktop.png",full_page=True)
    mobile = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone = mobile.new_page()
    phone.goto(url)
    phone.locator('[data-pick="N"]').tap()
    phone.screenshot(path=out/f"{stage}-mobile.png",full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.locator('[data-pick="E"]').tap()
    phone.locator("#commit").tap()
    assert "2 BEATS" in phone.locator("#footerStatus").inner_text()
    orders=["NE","SS","ES","NE","NH","EH"]
    for turn,order in enumerate(orders):
        for flag in order:
            page.keyboard.press(str("NESH".index(flag)+1))
        if turn==0:
            page.reload()
            assert page.locator(".slot.filled").count()==2
        page.locator("#commit").focus()
        page.keyboard.press("Enter")
    assert page.locator("#signalHeading").inner_text()=="Sirocco wins!"
    assert "beat 11" in page.locator("#currentGoal").inner_text()
    page.screenshot(path=out/f"{stage}-finish.png",full_page=True)
    page.locator("#reviewOpen").click()
    page.locator("#prev").click()
    assert "10 / 11" in page.locator("#dialogBody").inner_text()
    page.keyboard.press("Escape")
    page.locator("#courseOpen").click()
    with page.expect_download() as dl: page.locator("#export").click()
    payload=json.loads(pathlib.Path(dl.value.path()).read_text())
    assert payload["rounds"]==[list(a) for a in orders]
    (out/"meridian-412.json").write_text(json.dumps(payload,indent=2)+"\n")
    page.locator("#seed").fill("19"); page.locator("#sail").click()
    assert "0019" in page.locator("#courseNumber").inner_text()
    page.locator("#courseOpen").click()
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":1,"seed":999,"rounds":[["?",2]]}'})
    page.get_by_text("Invalid race sheet.",exact=False).wait_for()
    page.locator("#file").set_input_files({"name":"race.json","mimeType":"application/json","buffer":json.dumps(payload).encode()})
    page.wait_for_selector("dialog",state="hidden")
    assert page.locator("#signalHeading").inner_text()=="Sirocco wins!"
    assert not page.locator("#planning").is_visible()
    assert page.locator("#finishSheet").is_visible()
    page.locator("#rematch").click()
    assert page.locator("#wakeToggle").is_checked()
    for _ in range(2): page.keyboard.press("4")
    page.locator("#commit").click()
    assert "3 columns behind" in page.locator("#wakeCompare").inner_text()
    assert len(page.locator(".reveal-row").all())==2
    page.screenshot(path=out/f"{stage}-wake.png",full_page=True)
    page.locator("#wakeToggle").uncheck()
    page.reload()
    assert not page.locator("#wakeToggle").is_checked()
    assert "3 columns behind" in page.locator("#wakeCompare").inner_text()
    assert not errors, errors
    report={"browser":browser.version,"desktop":[1365,860],"mobile":[390,844],"seed":412,"orders":orders,"result":"Sirocco wins at beat 11","checks":["phone tap selects and commits","no mobile horizontal overflow","keyboard pick and hoist","reload pending queue","finish","replay previous beat","change seed","JSON export / invalid restore / valid restore","finish sheet replaces planning controls","same-seed ghost rematch yields 3-column deficit to previous wake","both flags revealed with rulings","ghost visibility and delta persist after reload"],"errors":errors}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    (out/f"{stage}-browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    browser.close()
