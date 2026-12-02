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
    page.locator("#longEdge").fill("180")
    assert page.locator("#folio").is_disabled()
    page.locator("#longEdge").fill("145")
    assert "145.0 × 88.4 mm" in page.locator("#physicalHint").inner_text()
    with page.expect_download() as event:
        page.locator("#folio").click()
    folio = Path(event.value.path()).read_text()
    assert "data:image/png;base64," in folio and "<script" not in folio
    other = browser.new_page()
    other.set_content(folio)
    assert other.locator(".masterPage").count() == 3
    assert other.locator("img").evaluate_all("(imgs)=>imgs.every(i=>i.complete && i.naturalWidth>800)")
    assert len({other.locator("img").nth(i).get_attribute("style") for i in range(3)})==1
    import fitz
    folio_pdf = other.pdf(prefer_css_page_size=True)
    with fitz.open(stream=folio_pdf, filetype="pdf") as pdf:
        assert len(pdf)==3
        for i,pdf_page in enumerate(pdf):
            assert "25 mm" in pdf_page.get_text() and f"Plate {i+1} of 3" in pdf_page.get_text()
            images=pdf_page.get_image_info()
            assert len(images)==1
            width_mm=(images[0]["bbox"][2]-images[0]["bbox"][0])*25.4/72
            assert abs(width_mm-888*145/820)<.25
    if args.stage=="v3":
        (out/"tidal-heron-folio.pdf").write_bytes(folio_pdf)
    other.close()
    with page.expect_download() as event:
        page.locator("#saveProject").click()
    project=Path(event.value.path())
    if args.stage=="v3":
        (out/"tidal-heron-offset.pullproof").write_bytes(project.read_bytes())
    data=json.loads(project.read_text())
    assert data["longEdge"]==145 and data["shifts"][1]==[12,0] and data["source"].startswith("data:image/png;base64,")
    with page.expect_download() as event:
        page.locator("#platePng").click()
    img=Image.open(event.value.path())
    assert img.width>820 and img.height>500
    with page.expect_download() as event:
        page.locator("#proofPng").click()
    assert Image.open(event.value.path()).size==img.size
    if args.stage=="v3":
        (out/"tidal-heron-offset.png").write_bytes(Path(event.value.path()).read_bytes())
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
    fixture=BytesIO()
    chess=Image.new("RGB",(4,4))
    chess.putdata([((255,255,255) if (x+y)%2 else (0,0,0)) for y in range(4) for x in range(4)])
    chess.save(fixture,"PNG")
    page.locator("#sourceFile").set_input_files({"name":"tiny.png","mimeType":"image/png","buffer":fixture.getvalue()})
    page.wait_for_function("document.getElementById('title').textContent==='tiny'")
    page.locator("#export").click()
    page.locator("#longEdge").fill("170")
    with page.expect_download() as event:
        page.locator("#folio").click()
    tiny_folio=browser.new_page()
    tiny_folio.set_content(Path(event.value.path()).read_text())
    with fitz.open(stream=tiny_folio.pdf(prefer_css_page_size=True), filetype="pdf") as pdf:
        assert len(pdf)==3
        for pdf_page in pdf:
            image_info=pdf_page.get_image_info()[0]
            width_mm=(image_info["bbox"][2]-image_info["bbox"][0])*25.4/72
            assert 183.7 < width_mm < 184.6
            scale=width_mm/image_info["width"]
            assert abs(820*scale-170)<.25
    tiny_folio.close()
    page.evaluate("window.print=()=>{document.body.dataset.printed='yes'}")
    page.locator("#print").click()
    page.wait_for_function("document.body.dataset.printed==='yes'")
    with fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype="pdf") as pdf:
        assert len(pdf)==3 and all("25 mm" in p.get_text() for p in pdf)
    page.locator("#guide").click(); page.locator("#restoreDemo").click()
    page.reload()
    page.wait_for_function("document.getElementById('preview').width>400")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=out/f"{args.stage}-mobile.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert not errors, errors
    browser.close()
server.server_close()
print("Browser passed: import, plate masks, offset, proof/master PNGs, reopened project, invalid-file preservation, downsample, offline folio, 4×4 input at 170 mm, PDF dimensions, print command and mobile width.")
