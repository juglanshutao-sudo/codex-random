"""Exercise the public file entry, editor, downloads and keyboard/touch paths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("QUILT_EVIDENCE", ROOT / "evidence"))
OUT.mkdir(parents=True, exist_ok=True)
samples = OUT / "samples"
samples.mkdir(exist_ok=True)
class DocumentHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(DocumentHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
uri = f"http://127.0.0.1:{server.server_port}/index.html"
log = {}
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1366, "height": 920}, device_scale_factor=1, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    def ready():
        page.wait_for_function("document.querySelector('#feedback').textContent.includes('Edges matched')")
    def click(sel):
        page.locator(sel).click()
    def save(sel, path):
        with page.expect_download() as pending:
            click(sel)
        pending.value.save_as(path)
    page.goto(uri)
    ready()
    page.screenshot(path=OUT / "desktop.png", full_page=True)
    save("#export", samples / "fenland.svg")
    svg = ET.parse(samples / "fenland.svg").getroot()
    assert svg.attrib["viewBox"] == "0 0 900 600"
    assert sum("clip-path" in node.attrib for node in svg.iter()) == 54
    initial = page.locator("#drawing").inner_html()
    click("#generate"); ready()
    assert page.locator("#drawing").inner_html() == initial
    click('#tiles button[data-id="t4"]'); click('[data-cell="0"]'); ready()
    click('#tiles button[data-id="t1"]'); click('[data-cell="1"]')
    page.wait_for_function("document.querySelector('#feedback').textContent.includes('No compatible map')")
    log["conflict"] = page.locator("#feedback").inner_text()
    assert page.locator("#cells .problem").count() == 2 and not page.locator("#export").is_enabled()
    page.screenshot(path=OUT / "conflict.png", full_page=True)
    click("#lift"); click('[data-cell="1"]'); ready()
    assert page.locator("#cells .pinned").count() == 1
    click("#add"); page.locator("#tile-name").fill("Copper crossing")
    for i,v in enumerate([1,2,1,2]): page.locator("#edge"+str(i)).select_option(str(v))
    page.locator("#motif").select_option("field"); page.locator("#tileform button[type=submit]").click(); ready()
    assert page.locator("#tiles button").count() == 13
    click("#edit"); page.locator("#tile-name").fill("Ferry crossing"); page.locator("#tileform button[type=submit]").click(); ready()
    click("#settings");page.locator("#map-name").fill("Upper Bracken");page.locator("#width").fill("7")
    page.locator("#height").fill("5");page.locator("#settingsform button[type=submit]").click(); ready()
    page.locator("#seed").fill("proof-427");page.locator("#seed").press("Enter");ready()
    save("#save", samples / "upper-bracken.quilt.json")
    project = json.loads((samples / "upper-bracken.quilt.json").read_text())
    assert (project["width"],project["height"],project["seed"],project["pins"]) == (7,5,"proof-427",{"0":"t4"})
    assert project["tiles"][-1]["edges"] == [1,2,1,2]
    map_before=page.locator("#drawing").inner_html()
    page.reload();ready();page.locator("#file").set_input_files(samples/"upper-bracken.quilt.json");page.wait_for_function("document.querySelector('#title').textContent==='Upper Bracken'");ready()
    assert page.locator("#drawing").inner_html()==map_before
    assert page.locator("#title").inner_text()=="Upper Bracken"
    bad = Path(tmp) / "malformed.json";bad.write_text('{"version": 9}')
    page.locator("#file").set_input_files(bad)
    page.wait_for_function("document.querySelector('#notice').textContent.includes('Could not open')")
    assert page.locator("#drawing").inner_html()==map_before
    click('#tiles button[data-id="t8"]')
    cell=page.locator('[data-cell="0"]');cell.focus();cell.press("ArrowRight");page.keyboard.press("Enter");ready()
    assert page.locator('[data-cell="1"]').evaluate("e=>e.classList.contains('pinned')")
    log["roundtrip"]={"dimensions":[7,5],"pins":project["pins"],"sameRenderedSVG":True,"customTile":project["tiles"][-1]}
    # JSON accepts code points that XML 1.0 forbids. Keep the editable title
    # intact and verify that every downloaded SVG title can be parsed.
    xml_cases = [("Field\fSurvey", "Field�Survey"),
                 ("浅滩 🌊 <&>\x00\x08\x1f\uffff\ufffe\ud800", "浅滩 🌊 <&>������")]
    xml_samples = []
    for number,(raw_title,expected_title) in enumerate(xml_cases):
        source=Path(tmp)/"xml-test.json"
        source.write_text(json.dumps({**project, "title":raw_title}))
        page.locator("#file").set_input_files(source)
        page.wait_for_function("document.querySelector('#title').textContent.startsWith("+json.dumps(raw_title[:3])+")")
        ready()
        saved=Path(tmp)/"saved.json"
        save("#save",saved)
        assert json.loads(saved.read_text())["title"] == raw_title
        exported=Path(tmp)/"edge-case.svg"
        save("#export",exported)
        root=ET.parse(exported).getroot()
        assert root.find("{http://www.w3.org/2000/svg}title").text == expected_title
        assert root.attrib["aria-label"] == expected_title
        xml_samples.append({"case":number+1,"normalizedSvgTitle":expected_title,"jsonTitlePreserved":True})
    log["xml10Exports"]=xml_samples
    context=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    phone=context.new_page();phone.goto(uri);phone.wait_for_selector("#cells button");phone.screenshot(path=OUT/"mobile.png",full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    phone.locator("#grid").tap();assert phone.locator("#cells").evaluate("e=>e.classList.contains('show-grid')")
    phone.locator("#zoom").tap();assert phone.locator("#scroll").evaluate("e=>e.scrollWidth>e.clientWidth")
    phone.locator('[data-cell="0"]').tap();phone.wait_for_selector("#cells .pinned")
    # Place the far corner and its neighbour using touch-size coordinate controls.
    phone.locator("#locate").tap()
    phone.locator("#address-col").select_option("8")
    phone.locator("#address-row").select_option("5")
    phone.locator("#address-tile").select_option("t3")
    phone.locator("#address-pin").tap()
    phone.wait_for_selector('[data-cell="53"].pinned')
    assert phone.locator("#brush-name").inner_text()=="Field station"
    phone.locator("#locate").tap()
    assert phone.locator("#address-mark").inner_text()=="I06"
    phone.locator("#address-col").select_option("7")
    assert phone.locator("#pin-requirements").inner_text()=="East needs Meadow (I06)"
    offered=phone.locator("#address-tile option").evaluate_all("options=>options.map(o=>o.value)")
    assert "t4" not in offered and "t9" in offered
    phone.locator("#address-tile").select_option("t9")
    # Wait for the browser-native touch flash behind the modal to finish.
    phone.wait_for_timeout(650)
    phone.screenshot(path=OUT/"mobile-placement.png")
    target_height=phone.locator("#address-pin").bounding_box()["height"]
    assert target_height>=44
    phone.locator("#address-pin").tap();phone.wait_for_selector('[data-cell="52"].pinned')
    phone.wait_for_function("document.querySelector('#feedback').textContent.includes('Edges matched')")
    raster_input=phone.locator("#drawing").inner_html()
    with phone.expect_download() as downloaded:
        phone.locator("#save").tap()
    mobile_project=samples/"corner-pins.quilt.json"
    downloaded.value.save_as(mobile_project)
    placed=json.loads(mobile_project.read_text())
    assert placed["pins"]=={"0":"t4","52":"t9","53":"t3"}
    phone.reload()
    phone.wait_for_selector("#cells button")
    phone.locator("#file").set_input_files(mobile_project)
    phone.wait_for_selector('[data-cell="53"].pinned')
    assert phone.locator("#drawing").inner_html()==raster_input
    with phone.expect_download() as downloaded:
        phone.locator("#export").tap()
    exported=Path(tmp)/"corner-pins.svg"
    downloaded.value.save_as(exported)
    assert ET.parse(exported).getroot().attrib["viewBox"]=="0 0 900 600"
    phone.locator("#locate").tap();phone.locator("#address-col").select_option("8")
    phone.locator("#address-row").select_option("5");phone.locator("#address-lift").tap()
    phone.wait_for_function("!document.querySelector('[data-cell=\"53\"]').classList.contains('pinned')")
    log["coordinatePlacement"]={"corner":"I06","westNeighbour":"H06","filteredChoices":offered,
         "required":"East needs Meadow (I06)","targetHeight":target_height,"savedPins":placed["pins"],
         "reopenedSameSVG":True,"svgParsed":True,"liftedAtAddress":True}
    blocked={**placed,"pins":{"0":"t1"},"tiles":[{**placed["tiles"][0],"edges":[1,2,0,0]}],"width":2,"height":2}
    source=Path(tmp)/"blocked.json";source.write_text(json.dumps(blocked))
    phone.locator("#file").set_input_files(source)
    phone.wait_for_function("document.querySelector('#feedback').textContent.includes('No compatible map')")
    phone.locator("#locate").tap();phone.locator("#address-col").select_option("1")
    assert phone.locator("#address-pin").is_disabled()
    assert phone.locator("#pin-requirements").inner_text()=="West needs Track (A01)"
    log["emptyCoordinateChoices"]="Blocked placement with named seam"
    assert not errors,errors
    svgpage=browser.new_page(viewport={"width":900,"height":600});svgpage.route("**/export.svg", lambda route: route.fulfill(body=(samples/"fenland.svg").read_bytes(),content_type="image/svg+xml"));svgpage.goto(uri.replace("index.html","export.svg"))
    assert svgpage.locator("svg").count()==1 and svgpage.locator("svg > title").text_content()=="Fenland study"
    svgpage.screenshot(path=OUT/"export.png")
    log.update({"browser":browser.version,"viewport":[1366,920],"phone":[390,844],"directIndexHTTP":True,
                "svgCells":54,"mobileWrap":True,"touchPin":True,"keyboardPin":True,"invalidImportKeptMap":True,"runtimeErrors":errors})
    browser.close()
server.shutdown()
(OUT / "browser.json").write_text(json.dumps(log,indent=2)+"\n")
print(json.dumps(log,ensure_ascii=False))
