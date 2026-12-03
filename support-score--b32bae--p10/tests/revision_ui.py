"""V2 counterexample and V3 cross-bar rehearsal via standard browser controls."""
import csv
import json
import threading
from fractions import Fraction
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
v2=root/"evidence"/"v2"
v3=root/"evidence"/"v3"
v2.mkdir(exist_ok=True)
v3.mkdir(exist_ok=True)
record={}
server=ThreadingHTTPServer(("127.0.0.1",48110),partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:48110/"

def download(page,id,path):
    with page.expect_download() as info: page.locator(id).click()
    info.value.save_as(path)

def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1366,"height":924},accept_downloads=True)
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(url)
    original=json.loads((root/"examples/phrase-1.json").read_text())
    probe={**original,"title":"单脚承托检验","initial":"L","bars":1,"instructions":"检查已经承重的左脚能否向前换落点。","events":[{"id":"a","lane":"LS","at":"0","dur":"2","dir":"F","kind":"move"}]}
    (v2/"probe.json").write_text(json.dumps(probe,ensure_ascii=False,indent=2)+"\n")
    page.locator("#fileBtn").click()
    page.locator("#import").set_input_files(v2/"probe.json")
    expect(page.locator("#issues")).to_contain_text("左脚起步缺少对侧承托")
    expect(page.locator("#play")).to_be_disabled()
    expect(page.locator("#csvBtn")).to_be_disabled()
    page.locator("#tbody").get_by_role("button",name="查看经过 2 拍",exact=True).click()
    expect(page.locator("#weight")).to_have_text("左脚")
    expect(page.locator("#phase")).to_have_text("保持")
    expect(page.locator('tr[data-t="192"] td').nth(3)).to_have_text("离地")
    page.evaluate("scrollTo(0,0)")
    expect(page.locator("#notice")).to_be_hidden(timeout=5000)
    page.screenshot(path=v2/"conflict.png",animations="disabled")
    page.locator("#fileBtn").click()
    expect(page.locator("#exportCsv")).to_be_disabled()
    expect(page.locator("#exportSvg")).to_be_disabled()
    download(page,"#json",v2/"draft.json")
    page.locator("#saveLocal").click()
    page.reload()
    page.locator("#fileBtn").click();page.locator("#restore").click()
    expect(page.locator('#issues')).to_contain_text("左脚起步缺少对侧承托")
    page.locator("#fileBtn").click();page.locator("#import").set_input_files(v2/"draft.json")
    expect(page.locator("button[data-fix=a]")).to_be_visible()
    page.locator("button[data-fix=a]").click()
    page.locator("[name=kind]").select_option("hold")
    page.get_by_role("button",name="应用",exact=True).click()
    expect(page.locator("#issues")).not_to_be_visible()
    expect(page.locator("#phase")).to_have_text("左脚持重")
    page.locator("#undoBtn").click()
    expect(page.locator("#play")).to_be_disabled()
    page.locator("button[data-fix=a]").click()
    page.locator("[name=kind]").select_option("hold")
    page.get_by_role("button",name="应用",exact=True).click()
    page.locator("#fileBtn").click()
    download(page,"#exportCsv",v2/"stationary.csv")
    download(page,"#json",v2/"stationary.json")
    download(page,"#exportSvg",v2/"stationary.svg")
    page.locator("#import").set_input_files(v2/"stationary.json")
    expect(page.locator("#play")).to_be_enabled()
    repaired=read_csv(v2/"stationary.csv")
    assert all(r["承重"]=="左脚" and r["右脚"]=="离地" and "释放" not in r["阶段"] for r in repaired)
    record["v2"]={"blocked_on_import_reload_edit":True,"blocked_exports":["SVG","CSV"],"editor_draft_roundtrip":True,"explicit_hold_csv_rows":len(repaired),"other_foot_was_released":False,"undo_returns_conflict":True}
    # The default phrase at 7/2 has weight in transit from the preceding step.
    page.locator("#libraryBtn").click();page.locator('[data-p="0"]').click()
    page.locator("#rangeBtn").click()
    page.locator("[name=from]").fill("7/2");page.locator("[name=to]").fill("3")
    page.get_by_role("button",name="设为循环").click()
    expect(page.locator("#formError")).to_contain_text("终点")
    page.locator("[name=to]").fill("13/3")
    expect(page.locator("#rangePreview")).to_contain_text("第 2 小节")
    page.get_by_role("button",name="设为循环").click()
    expect(page.locator("#weight")).to_have_text("换重中")
    expect(page.locator(".symbol.playing")).to_have_attribute("data-id","s3")
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('#rangeInfo').textContent.includes('第 2 遍')")
    page.locator("#play").click()
    stayed=int(page.locator("#seek").input_value())
    assert 336<=stayed<416
    page.locator("#rangeB").click()
    expect(page.locator("#barText")).to_have_text("第 2 / 4 小节")
    expect(page.locator("#phase")).to_have_text("右腿姿态")
    expect(page.locator(".symbol.playing")).to_have_attribute("data-id","s4")
    page.evaluate("scrollTo(0,0)");page.screenshot(path=v3/"desktop-range.png",animations="disabled")
    page.locator("#rangeBtn").click()
    download(page,"#rangeCsv",v3/"segment.csv")
    page.locator("#close").click()
    segment=read_csv(v3/"segment.csv")
    assert [Fraction(r["经过拍数"]) for r in segment]==[Fraction(7,2),4,Fraction(13,3)]
    assert [Fraction(r["片段内拍数"]) for r in segment]==[0,Fraction(1,2),Fraction(5,6)]
    assert [r["活动符号"] for r in segment]==["s3","s4","s4"]
    page.locator("#fileBtn").click()
    download(page,"#json",v3/"practice.json")
    page.locator("#import").set_input_files(v3/"practice.json")
    page.locator("#rangeB").click()
    expect(page.locator("#weight")).to_have_text("左脚")
    page.locator("#mirrorBtn").click()
    expect(page.locator("#weight")).to_have_text("右脚")
    page.locator("#rangeBtn").click();page.locator("#clearRange").click()
    expect(page.locator("#rangeInfo")).to_have_text("全曲播放")
    record["v3"]={"range":["7/2","13/3"],"period_beats":"5/6","reached_second_pass":True,"paused_tick":stayed,"segment_csv_rows":len(segment),"boundary_source_ids":[r["活动符号"] for r in segment],"mirror_end_support":"右脚","json_saved_and_reopened":True}
    # Touch selection on a phone, keyboard cancel and saved range on a clean device.
    m=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1).new_page()
    m.goto(url)
    m.locator("#fileBtn").tap();m.locator("#import").set_input_files(v3/"practice.json")
    m.locator("#rangeB").tap()
    expect(m.locator("#barText")).to_have_text("第 2 / 4 小节")
    m.locator("#rangeA").tap()
    expect(m.locator("#barText")).to_have_text("第 1 / 4 小节")
    m.locator(".symbol.playing").tap()
    m.locator("[name=dur]").fill("3")
    m.locator("#close").tap()
    expect(m.locator(".symbol.playing")).to_have_attribute("aria-label","s3 左脚承重 左 · 向左 1拍")
    m.locator("#rangeBtn").tap()
    m.wait_for_timeout(350)  # Allow native touch highlight to clear before capture.
    m.screenshot(path=v3/"mobile-range.png",animations="disabled")
    expect(m.locator("#rangePreview")).to_contain_text("入段")
    m.locator("#close").tap()
    m.locator("#libraryBtn").tap();m.locator("#isolate").tap()
    symbol=m.locator(".symbol").first
    symbol.focus();m.keyboard.press("Enter")
    m.locator("[name=lane]").select_option("LG")
    m.get_by_role("button",name="应用",exact=True).tap()
    expect(m.locator("#issues")).not_to_be_visible()
    m.locator("#next").tap();m.locator("#next").tap();m.locator("#next").tap();m.locator("#next").tap()
    expect(m.locator("#weight")).to_have_text("右脚")
    m.locator("#undoBtn").tap()
    expect(m.locator(".symbol").first).to_have_attribute("aria-label","s1 左脚承重 左 · 向前 2拍")
    assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors
    record["touch"]={"range_boundary_navigation":True,"cancel_preserves_symbol":True,"isolated_card_and_undo":True,"viewport":[390,844]}
    record["page_errors"]=errors
    browser.close()
(v3/"browser-results.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(record,ensure_ascii=False))
