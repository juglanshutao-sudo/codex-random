"""Real clicks, reloads, file downloads, and exact offline replay in Chromium."""
import json
from pathlib import Path
import subprocess
import tempfile
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"
server = ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/"
paths = json.loads(subprocess.check_output(["node", str(ROOT / "checks/spike.cjs")]))
def exact(page, text):
    return page.get_by_role("button",name=text,exact=True)
with sync_playwright() as p, tempfile.TemporaryDirectory() as folder:
    browser=p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1360,"height":880},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(URL)
    page.locator('[data-passenger="0"]').click()
    page.locator("#wait").click()
    page.reload()
    page.locator("#undo").click()
    assert page.locator('[data-passenger="0"]').get_attribute("aria-pressed")=="true"
    page.locator("#preview").click()
    page.locator("#dialogBody").get_by_text("最快还需",exact=False).first.wait_for()
    page.keyboard.press("Escape")
    assert "0 刻" in page.locator("#clock").inner_text()
    page.screenshot(path=OUT/"desktop.png",full_page=True)
    page.reload()
    assert page.locator('[data-passenger="0"]').get_attribute("aria-pressed")=="true"
    page.locator('[data-passenger="1"]').click()
    assert page.locator("#cross").is_disabled()
    assert "超深" in page.locator("#feedback").inner_text()
    page.locator('[data-passenger="1"]').click()
    page.locator("#cross").click()
    assert "柳东" in page.locator("#position").inner_text()
    page.reload()
    assert "1 刻" in page.locator("#clock").inner_text()
    page.locator("#undo").click()
    assert page.locator('[data-passenger="0"]').get_attribute("aria-pressed")=="true"
    for _ in range(3):
        page.locator("#wait").click()
    assert "误了渡期" in page.locator("#ending").inner_text()
    assert page.locator("#wait").is_disabled()
    page.locator("#after").click()
    assert page.locator("#ending").is_hidden()
    page.locator("#restart").click()
    page.locator("#confirm").click()
    assert "0 刻" in page.locator("#clock").inner_text()
    page.locator("#manifest").click()
    assert page.locator(".data tbody tr").count()==4
    page.keyboard.press("Escape")
    for i,data in enumerate(paths):
        for a in data["path"]:
            if a["type"]=="wait":
                page.locator("#wait").click()
            else:
                for j in a["ids"]:
                    page.locator(f'[data-passenger="{j}"]').click()
                page.locator("#cross").click()
        assert "全部按时抵岸" in page.locator("#ending").inner_text()
        page.locator("#log").click()
        with page.expect_download() as download:
            page.locator("#download").click()
        target=OUT/f"day-{i+1}.json"
        download.value.save_as(target)
        page.locator("#file").set_input_files(target)
        page.locator("#validation").get_by_text("复验通过",exact=False).wait_for()
        broken=json.loads(target.read_text())
        broken["records"][0]["water"]=99
        corrupt=Path(folder)/"changed.json"
        corrupt.write_text(json.dumps(broken))
        page.locator("#file").set_input_files(corrupt)
        page.locator("#validation").get_by_text("复验失败",exact=False).wait_for()
        page.locator("#close").click()
        if i<2: page.locator("#after").click()
    page.reload()
    assert "三班收渡" in page.locator("#ending").inner_text()
    page.screenshot(path=OUT/"settlement.png",full_page=True)
    page.locator("#after").click()
    assert page.get_by_text("个人最短",exact=False).count()==3
    page.locator("#close").click()
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
    mobile.goto(URL)
    mobile.locator('[data-passenger="0"]').tap()
    assert not mobile.evaluate("document.documentElement.scrollWidth>innerWidth")
    mobile.screenshot(path=OUT/"mobile.png",full_page=True)
    mobile.locator("#cross").tap()
    assert "柳东" in mobile.locator("#position").inner_text()
    mobile.locator("#manifest").tap()
    assert mobile.locator("dialog").is_visible()
    mobile.wait_for_timeout(400)  # The native tap highlight fades after a touch.
    mobile.screenshot(path=OUT/"mobile-manifest.png",full_page=True)
    mobile.locator("#close").tap()
    mobile.evaluate("localStorage.setItem('reed-ferry-ledger-v1','invalid')")
    mobile.reload()
    assert "旧存档不可读" in mobile.locator("#storageNotice").inner_text()
    assert not errors,errors
    print("Chromium",browser.version,"· 3 campaigns, 3 browser export/replays, 3 tamper rejections, desktop/mobile screenshots, overload, undo, deadline, restart, reload, and corrupt save passed.")
    browser.close()
