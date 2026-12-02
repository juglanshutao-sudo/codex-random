"""Run against a new local server, exercise file transfers in separate browser contexts."""
import argparse, functools, http.server, json, shutil, tempfile, threading
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
out=parser.parse_args().out.resolve()
out.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=BASE))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
with tempfile.TemporaryDirectory() as td, sync_playwright() as runtime:
    browser=runtime.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1350,"height":900}, reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator("#next").click()
    page.select_option("#thread","Copper")
    assert "with Ochre" in page.locator("#traceInfo").inner_text()
    page.screenshot(path=out/"desktop.png")
    page.select_option("#word","CTC")
    page.fill("#px","24.5")
    page.locator("#edit button").click()
    assert "with Flax" in page.locator("#traceInfo").inner_text()
    with page.expect_download() as dl: page.locator("#save").click()
    saved=Path(td)/"teaching.json"
    dl.value.save_as(saved)
    with page.expect_download() as dl: page.locator("#print").click()
    sheet=Path(td)/"pins.svg"
    dl.value.save_as(sheet)
    root=ET.parse(sheet).getroot()
    assert root.attrib['width']=='150mm'
    assert root.find(".//*[@data-pin='S2']").attrib['cx']=='24.5'
    assert len(root.findall(".//*[@data-pin]"))==13
    page.close()
    phone=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
    phone.goto(url)
    phone.locator("#file").set_input_files(saved)
    phone.wait_for_function("document.querySelector('#notice').innerText.includes('Opened')")
    phone.select_option("#thread","Copper");phone.click("#next")
    assert phone.locator("#word").input_value()=="CTC" and phone.locator("#px").input_value()=="24.5"
    assert "with Flax" in phone.locator("#traceInfo").inner_text()
    assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
    phone.screenshot(path=out/"narrow.png")
    broken=json.loads(saved.read_text());broken["sites"][2]["in"][0]="A"
    phone.locator("#file").set_input_files({"name":"fork.json","mimeType":"application/json","buffer":json.dumps(broken).encode()})
    phone.wait_for_function("document.querySelector('#notice').innerText.includes('Step 3')")
    assert phone.locator("#px").input_value()=="24.5"
    phone.click("#prev");assert phone.locator("#prev").is_disabled()
    phone.locator('#drawing [data-index="5"]').focus();phone.keyboard.press("Enter")
    assert phone.locator("#badge").inner_text()=="6"
    assert not errors,errors
    browser.close()
server.shutdown()
print("PASS desktop trace, changed partner, physical SVG, downloaded JSON reopened in a fresh narrow context, failed import preserves last pattern, keyboard pin selection, no horizontal overflow or page errors.")
