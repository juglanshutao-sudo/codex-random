"""Chromium desk and touch-device workflow. Serves only the project directory through loopback."""
import json
import threading
import csv
import xml.etree.ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
out = root / "evidence" / "v3" / "full-flow"
out.mkdir(parents=True,exist_ok=True)
results = {}
server=ThreadingHTTPServer(('127.0.0.1',48110),partial(SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:48110/'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"])
    desk = browser.new_context(viewport={"width":1366, "height":924}, accept_downloads=True)
    page = desk.new_page()
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto(url)
    page.locator("h1").wait_for()
    expect(page.locator("#phase")).to_have_text("左脚触地")
    page.screenshot(path=out/"desktop.png", animations="disabled")
    page.locator("#next").click()
    page.locator("#next").click()
    expect(page.locator("#weight")).to_have_text("换重中")
    results["two_beat_at_1"] = page.locator("#phase").inner_text()
    page.locator("#next").click()
    page.locator("#next").click()
    expect(page.locator("#weight")).to_have_text("左脚")
    # Move the exact same glyph to the adjacent left gesture lane.
    sym=page.locator('.symbol[data-id="s1"]').bounding_box()
    dest=page.locator('[data-lane="LG"]').bounding_box()
    page.mouse.move(sym["x"]+8,sym["y"]+sym["height"]/2)
    page.mouse.down()
    page.mouse.move(dest["x"]+dest["width"]/2,sym["y"]+sym["height"]/2,steps=10)
    page.mouse.up()
    expect(page.locator('#weight')).to_have_text("右脚")
    results["gesture_at_2"] = page.locator("#weight").inner_text()
    # The following right step now lacks support. Keep its right weight in place.
    expect(page.locator("#issues")).to_contain_text("右脚起步缺少对侧承托")
    page.locator('[data-fix="s2"]').first.click()
    page.locator('[name=kind]').select_option("hold")
    page.get_by_role("button",name="应用",exact=True).click()
    expect(page.locator("#issues")).not_to_be_visible()
    # Edit and local save / fresh reload / restore.
    page.locator('.symbol[data-id="s1"]').click()
    page.locator('[name=dur]').fill("3/2")
    page.get_by_role("button",name="应用",exact=True).click()
    expect(page.locator('.symbol[data-id="s1"]')).to_have_attribute("aria-label","s1 左腿姿态 左 · 向前 3/2拍")
    page.locator("#fileBtn").click()
    page.locator("#saveLocal").click()
    page.reload()
    page.locator("#fileBtn").click()
    page.locator("#restore").click()
    expect(page.locator('.symbol[data-id="s1"]')).to_have_attribute("aria-label","s1 左腿姿态 左 · 向前 3/2拍")
    page.locator("#mirrorBtn").click()
    expect(page.locator('.symbol[data-id="s1"]')).to_have_attribute("aria-label","s1 右腿姿态 右 · 向前 3/2拍")
    page.locator("#mirrorBtn").click()
    page.locator("#fileBtn").click()
    for id,name in [("json","session.json"),("exportSvg","score.svg"),("exportCsv","beats.csv")]:
        with page.expect_download() as info: page.locator("#"+id).click()
        info.value.save_as(out/name)
    reopened=json.loads((out/"session.json").read_text())
    edited=next(e for e in reopened["events"] if e["id"]=="s1")
    assert edited["lane"]=="LG" and edited["dur"]=="3/2"
    svg=ET.parse(out/"score.svg").getroot()
    ns="{http://www.w3.org/2000/svg}"
    assert len(svg.findall(".//"+ns+"svg"))==reopened["bars"]
    assert all("cursor"!=el.get("id") for el in svg.iter())
    with (out/"beats.csv").open(encoding="utf-8-sig",newline="") as fh:
        rows=list(csv.DictReader(fh))
    assert rows[0]["左脚"]=="姿态 · 向前" and rows[-1]["经过拍数"]=="16"
    results["exports"]={"score_panels":len(svg.findall(".//"+ns+"svg")),"csv_rows":len(rows),"json_lane":edited["lane"],"json_duration":edited["dur"]}
    # A failed import keeps the current document and allows retrying.
    page.locator("#import").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"oops": 1}'})
    expect(page.locator("#fileError")).to_contain_text("打开失败")
    page.locator("#import").set_input_files(out/"session.json")
    expect(page.locator("#modal")).not_to_be_visible()
    expect(page.locator('.symbol[data-id="s1"]')).to_have_attribute("aria-label","s1 左腿姿态 左 · 向前 3/2拍")
    # Put an already loaded foot in its gesture column, then repair by id.
    page.locator('.symbol[data-id="s1"]').click()
    page.locator('[name=lane]').select_option("RG")
    page.get_by_role("button",name="应用",exact=True).click()
    expect(page.locator("#issues")).to_contain_text("右脚")
    expect(page.locator("#play")).to_be_disabled()
    page.locator('[data-fix="s1"]').first.click()
    page.locator('[name=lane]').select_option("LG")
    page.get_by_role("button",name="应用",exact=True).click()
    expect(page.locator("#issues")).not_to_be_visible()
    page.locator("#play").click()
    page.wait_for_function("Number(document.querySelector('#seek').value) > 52")
    page.locator("#play").click()
    results["playback_tick_after_wait"]=int(page.locator("#seek").input_value())
    page.locator("#nextBar").click()
    expect(page.locator("#barText")).to_contain_text("第 2")
    results["desktop_errors"]=errors
    assert not errors
    phone=browser.new_context(viewport={"width":390, "height":844}, is_mobile=True, device_scale_factor=1, has_touch=True)
    m=phone.new_page()
    m.goto(url)
    m.screenshot(path=out/"mobile.png",animations="disabled")
    m.locator("#libraryBtn").tap()
    m.locator('[data-p="1"]').tap()
    expect(m.locator("h1")).to_have_text("三拍潮汐")
    m.locator("#next").tap()
    m.locator("#next").tap()
    m.locator("#next").tap()
    expect(m.locator("#weight")).to_have_text("换重中")
    m.locator("#mirrorBtn").tap()
    expect(m.locator("#phase")).to_have_text("左脚承接")
    m.locator(".floorCard").scroll_into_view_if_needed()
    m.screenshot(path=out/"mobile-playback.png",animations="disabled")
    m.locator("#mirrorBtn").tap()
    m.locator("#addBtn").tap()
    m.locator("[name=dur]").fill("0")
    m.get_by_role("button",name="应用",exact=True).tap()
    expect(m.locator("#formError")).to_contain_text("零")
    m.locator("#close").tap()
    m.locator("#settingsBtn").tap()
    m.locator("[name=bars]").fill("8")
    m.get_by_role("button",name="应用",exact=True).tap()
    expect(m.locator("#endLabel")).to_have_text("24 拍")
    assert m.evaluate("document.documentElement.scrollWidth <= innerWidth")
    results["phone"]={"viewport":[390,844],"loaded":"三拍潮汐","mirrored_at_3_2":"左脚承接","expanded_total":"24 拍","horizontal_overflow":False}
    # Build an eight-bar document from the blank editor, then reopen from disk.
    m.locator("#libraryBtn").tap();m.locator("#blank").tap()
    m.locator("#settingsBtn").tap()
    m.locator("[name=title]").fill("八小节排练")
    m.locator("[name=bars]").fill("8")
    m.get_by_role("button",name="应用",exact=True).tap()
    for lane,at,duration in [("LS","0","1/3"),("RS","31","1")]:
        m.locator("#addBtn").tap()
        m.locator("[name=lane]").select_option(lane)
        m.locator("[name=at]").fill(at)
        m.locator("[name=dur]").fill(duration)
        m.get_by_role("button",name="应用",exact=True).tap()
    expect(m.locator("#barText")).to_have_text("第 8 / 8 小节")
    m.locator("#fileBtn").tap()
    with m.expect_download() as eighth: m.locator("#json").tap()
    eighth.value.save_as(out/"eight-bars.json")
    m.locator("#import").set_input_files(out/"eight-bars.json")
    expect(m.locator("h1")).to_have_text("八小节排练")
    expect(m.locator("#endLabel")).to_have_text("32 拍")
    results["eight_bar_roundtrip"] = json.loads((out/"eight-bars.json").read_text())["events"]
    browser.close()
(out/"ui-results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(results,ensure_ascii=False))
