"""Optional interactive verification and screenshots. Requires Playwright and Chromium."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import tempfile
import json
import shutil
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=root)) as server, sync_playwright() as p, tempfile.TemporaryDirectory() as temporary:
    Thread(target=server.serve_forever, daemon=True).start()
    b=p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
    page=b.new_page(viewport={"width":1380,"height":950}, device_scale_factor=1, reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    def value(id):
        return page.locator("#"+id).inner_text()
    assert value("state")=="异 k 乘积" and value("time")=="02"
    assert "3 个单元标签出错但数值偶合" in value("verdict")
    page.screenshot(path=root/"evidence/desktop.png",full_page=True)
    page.locator("#jump").click()
    assert value("time")=="01" and value("state")=="单侧空泡"
    page.locator("#cross").click()
    page.locator('[data-pos="0,2"]').click()
    assert value("pe")=="PE [0, 2]"
    with page.expect_download() as info:
        page.locator("#export").click()
    replay=Path(temporary)/"replay.json"
    info.value.save_as(replay)
    assert json.loads(replay.read_text())["view"]=={"t":2,"i":0,"j":2}
    page.locator("#next").click()
    page.locator("#file").set_input_files(replay)
    page.wait_for_function("document.querySelector('#time').textContent === '02'")
    assert value("pe")=="PE [0, 2]"
    page.locator("#repair").click()
    assert page.locator("#jump").is_disabled()
    page.locator("#lane").select_option("B0")
    page.locator("#offset").fill("-2")
    page.locator("#applyOffset").click()
    page.locator("#jump").click()
    assert value("time")=="-2"
    page.locator("#file").set_input_files(root/"examples/iris.json")
    page.wait_for_function("document.querySelectorAll('.cell').length === 6")
    page.locator("#editor summary").click()
    page.locator("#input").fill('{"A":[[1,2]],"B":[[1]]}')
    page.locator("#apply").click()
    assert "须等于" in value("status") and page.locator(".cell").count()==6
    page.locator("#input").fill('{"A":[[0]],"B":[[-3]]}')
    page.locator("#apply").click()
    assert value("state")=="同 k" and "0 × -3" in value("equation")
    page.locator("#preset").select_option("coincidence")
    page.locator("#scrub").focus()
    page.keyboard.press("End")
    assert value("time")=="06"
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('#time').textContent === '01'")
    page.locator("#play").click()
    assert value("play")=="播放"
    page.locator("#editor summary").click()
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#cross").click()
    page.evaluate("window.scrollTo(0,0)")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.screenshot(path=root/"evidence/narrow.png",full_page=True)
    page.set_viewport_size({"width":1380,"height":950})
    page.locator("#editor summary").click()
    for shift in [2,-2]:
        sample={"A":[[2,3]],"B":[[5],[7]],"rowOffsets":[shift],"colOffsets":[shift]}
        page.locator("#input").fill(json.dumps(sample))
        page.locator("#apply").click()
        assert "共同偏移" in value("alignTitle") and page.locator("#minimal").is_disabled()
        assert value("actual")=="31" and page.locator("#cross").is_disabled()
    sample.update(rowOffsets=[1],colOffsets=[0])
    page.locator("#input").fill(json.dumps(sample))
    page.locator("#apply").click()
    assert value("actual")=="14" and "A0：+1 → 0" in value("alignDetail")
    page.locator("#minimal").click()
    assert value("actual")=="31" and page.locator("#cross").is_disabled()
    page.locator("#undo").click()
    assert value("actual")=="14" and value("time")=="01"
    page.locator("#file").set_input_files(root/"examples/negative-wave.json")
    page.wait_for_function("document.querySelectorAll('.cell').length === 4")
    assert "A1：+1 → -2" in value("alignDetail")
    page.locator('[data-pos="0,0"]').click()
    with page.expect_download() as info:
        page.locator("#vcd").click()
    wave=Path(temporary)/"export.vcd"
    info.value.save_as(wave)
    assert wave.read_bytes()==(root/"evidence/negative-zero.vcd").read_bytes()
    page.locator("#minimal").click()
    assert "共同偏移 -2" in value("alignTitle")
    with page.expect_download() as info:
        page.locator("#export").click()
    info.value.save_as(replay)
    repaired=json.loads(replay.read_text())
    assert repaired["config"]["rowOffsets"]==repaired["config"]["colOffsets"]==[-2,-2]
    assert repaired["view"]["t"]==-2
    page.locator("#undo").click()
    assert "相对错拍" in value("alignTitle")
    page.locator("#file").set_input_files(replay)
    page.wait_for_function("document.querySelector('#alignTitle').textContent.includes('共同偏移')")
    assert value("actual").split()==["-4","-6","6","9"] and value("time")=="-2"
    assert not errors,errors
    print("Browser OK: initial coincidence, first events, cell selection, save/reload, repair, negative time, field sample, invalid/valid custom JSON, keyboard seek, play/pause, narrow layout.")
    print("V3 browser OK: custom common +2/-2 => 31 with no edits; relative A+1 => 14 -> 31 -> undo 14; preserve -2 majority; downloaded VCD byte-identical to CLI; repaired replay reload at tick -2, output [[-4,-6],[6,9]].")
    b.close()
