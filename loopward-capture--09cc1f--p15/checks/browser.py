"""Execute complete games through the same SVG cells and controls used by players."""
import functools
import http.server
import json
import os
import shutil
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def new_game(p, setup, mode):
    p.locator("#newgame").click()
    p.locator("#start").select_option(setup)
    p.locator("#opponent").select_option(mode)
    p.locator("#accept").click()
    expect(p.locator("#dialog")).not_to_be_visible()

def cell(p, n):
    return p.locator(f'#board [data-cell="{n}"]')

def play(p, move):
    start, end, d = move
    cell(p, start).click()
    cell(p, end).click()
    if d >= 0:
        for _ in range(4):
            if int(p.locator("[data-route]").get_attribute("data-route")) == d:
                break
            p.locator("#swap").click()
        assert int(p.locator("[data-route]").get_attribute("data-route")) == d
        p.locator("#confirm").click()

def shot(p, name):
    p.evaluate("window.scrollTo(0,0)")
    assert p.evaluate("document.documentElement.scrollWidth === innerWidth")
    p.screenshot(path=OUT/name, animations="disabled")

def verify_match(p, mode):
    match = json.loads((OUT/(mode+"-match.json")).read_text())
    new_game(p, "full", mode)
    if mode=="local":
        shot(p, "desktop-opening.png")
    for i, move in enumerate(match["moves"]):
        if mode == "local" or i % 2 == 0:
            play(p, move)
        expect(p.locator("#cursor")).to_have_text(f"{i+1} / {i+1}",timeout=6000)
    expect(p.locator("#turn")).to_have_text("青方胜" if mode == "local" else "朱方胜")
    with p.expect_download() as response:
        p.locator("#save").click()
    downloaded=json.loads(Path(response.value.path()).read_text())
    assert downloaded==match
    if mode=="local":
        shot(p,"desktop-ending.png")
    print(mode,"completed through controls",len(match["moves"]),"plies;",p.locator("#turn").inner_text(),"and downloaded every move")
    p.locator("#first").click()
    expect(p.locator("#jc")).to_have_text("12")
    p.locator("#next").click()
    expect(p.locator("#cursor")).to_have_text("1 / "+str(len(match["moves"])))
    p.locator("#last").click()
    p.reload()
    expect(p.locator("#cursor")).to_have_text(f'{len(match["moves"])} / {len(match["moves"])}')
    new_game(p,"intro","local")
    p.locator("#file").set_input_files(OUT/(mode+"-match.json"))
    expect(p.locator("#turn")).to_have_text("青方胜" if mode == "local" else "朱方胜")
    p.locator("#file").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b'{"version":9}'})
    expect(p.locator("#notice")).to_contain_text("导入失败")
    expect(p.locator("#cursor")).to_have_text(f'{len(match["moves"])} / {len(match["moves"])}')

handler=functools.partial(Quiet,directory=str(ROOT.parent))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    print("Chromium",browser.version)
    url=f"http://127.0.0.1:{server.server_port}/{ROOT.name}/"
    page=browser.new_page(viewport={"width":1280,"height":900}, reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto(url)
    page.locator("#rules").click()
    expect(page.locator("#dialogBody")).to_contain_text("切线")
    page.keyboard.press("Escape")
    cell(page,7).focus()
    page.keyboard.press("Enter")
    page.keyboard.press("ArrowRight")
    expect(cell(page,8)).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#barTitle")).to_contain_text("B5 → C5")
    shot(page,"desktop-route.png")
    page.locator("#confirm").click()
    expect(page.locator("#rc")).to_have_text("2")
    verify_match(page,"local")
    verify_match(page,"solo")
    phone=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    phone.on("pageerror",lambda error:errors.append(str(error)))
    phone.goto(url)
    new_game(phone,"fork","local")
    cell(phone,7).tap()
    cell(phone,34).tap()
    phone.locator("#swap").tap()
    expect(phone.locator("#barInfo")).to_contain_text("路线 2/4")
    cell(phone,35).tap()
    expect(phone.locator("#confirm")).not_to_be_visible()
    expect(phone.locator("#cursor")).to_have_text("0 / 0")
    cell(phone,34).tap()
    phone.locator("#swap").tap()
    steps = int(phone.locator("#step").get_attribute("max"))
    labels = []
    for i in range(steps+1):
        phone.locator("#step").fill(str(i))
        labels.append(phone.locator("#station").inner_text())
        assert phone.locator("#cursor").inner_text() == "0 / 0"
    assert labels[0].startswith("起点") and "E1" in labels[-1]
    assert any("环" in item for item in labels)
    print("Independent route steps:", labels)
    shot(phone,"mobile-route.png")
    phone.locator("#confirm").tap()
    expect(phone.locator("#turn")).to_have_text("青方胜")
    shot(phone,"mobile-ending.png")
    phone.locator("#prev").tap()
    expect(phone.locator("#cursor")).to_have_text("0 / 1")
    phone.locator("#last").tap()
    expect(phone.locator("#turn")).to_have_text("青方胜")
    new_game(phone,"full","local")
    phone.locator("#draw").tap()
    phone.locator("#cancel").tap()
    expect(phone.locator("#turn")).to_have_text("青方行棋")
    phone.locator("#draw").tap()
    phone.locator("#accept").tap()
    expect(phone.locator("#turn")).to_have_text("和棋")
    phone.reload()
    expect(phone.locator("#turn")).to_have_text("和棋")
    assert not errors, errors
    print("1280×900 desktop, 390×844 touch, four-way route selection, keyboard, draw refusal/acceptance, rewind, export, import, invalid import and persisted reopening passed. Page errors:",errors)
    browser.close()
    server.shutdown()
