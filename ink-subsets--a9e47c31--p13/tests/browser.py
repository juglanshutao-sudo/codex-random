"""Serve the static project on loopback and exercise the public UI in Chromium."""
from pathlib import Path
import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
import shutil
import tempfile
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--stage", default="local")
parser.add_argument("--chromium", default="chromium")
parser.add_argument("--output", type=Path, default=Path(tempfile.gettempdir()) / "pullproof-test")
args = parser.parse_args()
out = args.output
out.mkdir(exist_ok=True, parents=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which(args.chromium) or args.chromium, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width":1440, "height":960}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.wait_for_function("document.getElementById('preview').width>400")
    page.screenshot(path=out/f"{args.stage}-desktop.png",full_page=True)
    assert page.locator(".plateButton").count()==3
    page.locator(".plateButton").nth(1).click()
    assert page.locator("#proofLabel").inner_text().startswith("PLATE 2")
    page.locator("[data-view=shift]").click()
    original = page.locator("#preview").evaluate("(c)=>c.toDataURL()")
    page.get_by_label("X (px)").fill("12")
    page.get_by_label("X (px)").press("Tab")
    assert page.locator("#preview").evaluate("(c)=>c.toDataURL()")!=original
    page.locator("#export").click()
    with page.expect_download() as event:
        page.locator("#saveProject").click()
    project=Path(event.value.path())
    data=json.loads(project.read_text())
    assert data["shifts"][1]==[12,0] and data["source"].startswith("data:image/png;base64,")
    with page.expect_download() as event:
        page.locator("#platePng").click()
    img=Image.open(event.value.path())
    assert img.width>820 and img.height>500
    with page.expect_download() as event:
        page.locator("#proofPng").click()
    assert Image.open(event.value.path()).size==img.size
    page.locator("#close").click()
    page.locator("#set").select_option("ochre")
    assert page.locator(".plateButton").count()==2 and page.locator("#swatches button").count()==4
    page.locator("#sourceFile").set_input_files({"name":"edition.pullproof","mimeType":"application/json","buffer":project.read_bytes()})
    page.wait_for_function("document.querySelectorAll('.plateButton').length===3")
    assert page.get_by_label("X (px)").input_value()=="12"
    page.locator("#sourceFile").set_input_files({"name":"bad.pullproof","mimeType":"application/json","buffer":b'{"format":"bad"}'})
    page.wait_for_function("document.getElementById('status').textContent.startsWith('Could not import')")
    assert page.get_by_label("X (px)").input_value()=="12"
    data=BytesIO()
    Image.new("RGBA",(1200,360),(255,0,0,128)).save(data,"PNG")
    page.locator("#sourceFile").set_input_files({"name":"portrait.png","mimeType":"image/png","buffer":data.getvalue()})
    page.wait_for_function("document.getElementById('title').textContent==='portrait'")
    assert "1000 × 300" in page.locator("#dimensions").inner_text()
    page.locator("#guide").click(); page.locator("#restoreDemo").click()
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=out/f"{args.stage}-mobile.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert not errors, errors
    browser.close()
server.server_close()
print("Browser passed: local HTTP launch, plates, shift, PNGs, reopened project, invalid-file recovery, imported PNG downsample, mobile width.")
