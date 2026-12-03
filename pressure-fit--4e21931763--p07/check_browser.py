"""Exercise the local HTML file, CSV input, recalculation, exports, and reimport."""
from pathlib import Path
import tempfile, json, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
base = Path(__file__).resolve().parent
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=base)) as httpd, sync_playwright() as pl, tempfile.TemporaryDirectory() as temporary:
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    browser = pl.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1280,"height":850},device_scale_factor=1,accept_downloads=True)
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{httpd.server_port}/demo.html")
    assert page.locator("#q").inner_text()=="399.7"
    assert page.locator("#table tr").count()==12
    page.screenshot(path=str(base/"evidence/desktop.png"))
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=str(base/"evidence/mobile.png"))
    page.locator("#diagnostics").scroll_into_view_if_needed()
    assert "0.99783" in page.locator("#diagnostics").inner_text()
    page.locator("#minNet").fill("52")
    page.get_by_role("button",name="计算情景").click()
    assert "408.96" in page.locator("#studyResult").inner_text() and "外推" in page.locator("#studyResult").inner_text()
    page.locator("#sensitivity").screenshot(path=str(base/"evidence/mobile-study.png"))
    page.locator("#minNet").fill("65")
    page.get_by_role("button",name="计算情景").click()
    assert page.locator("#saveStudy").is_disabled()
    page.locator("#minNet").fill("0")
    page.get_by_role("button",name="计算情景").click()
    assert "399.526" in page.locator("#studyResult").inner_text()
    with page.expect_download() as download:page.locator("#saveStudy").click()
    download.value.save_as(Path(temporary)/"sensitivity.json")
    observed=json.loads((Path(temporary)/"sensitivity.json").read_text())
    expected=json.loads((base/"evidence/study-full.json").read_text())
    assert observed["run"]==expected["run"]
    assert abs(observed["analysis"]["combinedScenarioResults"][0]-expected["analysis"]["combinedScenarioResults"][0])<1e-8
    page.set_viewport_size({"width":1280,"height":850})
    page.locator("#edit").click()
    page.locator('[name=flowKind]').select_option("fan")
    page.get_by_role("button",name="应用并归算").click()
    assert "Qenv" in page.locator("#editError").inner_text()
    page.locator('[name=flowKind]').select_option("envelope")
    page.locator('#csvFile').set_input_files(str(base/"data/dtu-readings.csv"))
    page.locator('[name=volumeM3]').fill("500")
    page.get_by_role("button",name="应用并归算").click()
    assert page.locator("#ach").inner_text()=="2.878"
    page.locator("#reference").fill("80")
    page.locator("#reference").press("Tab")
    assert page.locator("#state").inner_text()=="区间外推"
    for id,filename in [("save","case.json"),("exportCsv","out.csv")]:
        with page.expect_download() as dl:page.locator("#"+id).click()
        dl.value.save_as(Path(temporary)/filename)
    exported=json.loads((Path(temporary)/"case.json").read_text())
    assert exported["referencePa"]==80 and exported["runs"][0]["volumeM3"]==500
    assert len((Path(temporary)/"out.csv").read_text().splitlines())==13
    q=page.locator("#q").inner_text();page.reload()
    page.locator("#open").set_input_files(str(Path(temporary)/"case.json"))
    page.wait_for_function("document.getElementById('state').textContent==='区间外推'")
    assert page.locator("#q").inner_text()==q
    page.locator("#open").set_input_files(str(base/"data/retrofit-demo.json"))
    page.wait_for_function("document.querySelectorAll('#switch option').length===2")
    assert "-21.74%" in page.locator("#comparison").inner_text()
    page.locator("#switch").select_option("1")
    assert "m3/h" in page.locator("#basis").inner_text()
    page.locator('#newRun').click()
    page.locator('[name=name]').fill("正压复核")
    page.locator('[name=direction]').select_option("positive")
    page.locator('[name=pressureMode]').select_option("corrected")
    page.locator('[name=source]').fill("合成示例")
    page.locator('[name=csv]').fill("pressure_pa,flow\n15,120\n30,180\n55,250")
    page.get_by_role("button",name="应用并归算").click()
    assert page.locator("#switch option").count()==3
    page.evaluate("window.print=()=>window.printRequested=true")
    page.locator("#print").click()
    assert page.evaluate("window.printRequested")
    page.emulate_media(media="print")
    page.pdf(path=str(Path(temporary)/"report.pdf"),format="A4")
    assert (Path(temporary)/"report.pdf").stat().st_size>5000
    assert not errors, errors
    print("Chromium",browser.version,"desktop 1280x850 / mobile 390x844")
    print("12 DTU points, screenshot + mobile width, fan-flow rejection/recovery, CSV import, volume edit, 80 Pa extrapolation, workspace + residual download, exact displayed Q on reopen, retrofit comparison, new positive series and print-to-PDF: PASS")
    print("V3 mobile sensitivity: 52 Pa subset, extrapolation, empty range failure and recovery, browser/CLI JSON endpoints agree.")
    browser.close()
