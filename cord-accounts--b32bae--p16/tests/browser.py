"""Exercise the offline entry point in Chromium, save screenshots and checks."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/"evidence"
checks=[]
@contextmanager
def local_site():
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    with ThreadingHTTPServer(("127.0.0.1",48116),partial(QuietHandler,directory=str(ROOT))) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try: yield "http://127.0.0.1:48116/index.html"
        finally: server.shutdown(); thread.join()

with local_site() as url, sync_playwright() as driver, TemporaryDirectory() as temp:
    browser=driver.chromium.launch(executable_path=os.environ.get("CHROME") or shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(url)
    page.locator("#visibility").wait_for()
    assert "9 组相容读法" in page.locator(".result").inner_text()
    page.screenshot(path=out/"desktop.png")
    page.get_by_role("button",name="选择 P1 十位",exact=True).click()
    assert page.locator("#knot").input_value()=="empty"
    page.locator('[data-place="2"]').click()
    page.locator("#visibility").select_option("whole")
    assert "尚未解释" in page.locator(".result").inner_text()
    page.locator("#knot").select_option("eight")
    assert "1 组相容读法" in page.locator(".result").inner_text()
    checks+=["SVG select and known empty tens","changing visibility alone leaves knot pending","eight at P1 ones narrows nine solutions to one"]
    with page.expect_download() as download:
        page.locator("#save").click()
    saved=Path(temp)/"reopened.json"
    download.value.save_as(saved)
    content=json.loads(saved.read_text())
    assert content["cords"]["P1"][2]=={"kind":"eight"}
    page.locator("#sample").select_option("conflict")
    page.get_by_role("button",name="核对账目",exact=True).click()
    assert "观察与汇总矛盾" in page.locator(".status-title").inner_text()
    assert "101 + 29 = 130" in page.locator(".wit").inner_text()
    page.locator("[data-remove]").click()
    assert "1 组" in page.locator(".status-title").inner_text()
    page.locator("#declare").click()
    assert "矛盾" in page.locator(".status-title").inner_text()
    checks+=["explicit remove and redeclare recovers and recreates arithmetic conflict"]
    page.locator("#file").set_input_files(str(saved))
    page.get_by_role("button",name="保留当前记录").click()
    assert "矛盾" in page.locator(".status-title").inner_text()
    page.locator("#file").set_input_files(str(saved))
    page.locator("dialog button[value=replace]").click()
    assert "1 组" in page.locator(".result").inner_text()
    assert page.locator("#knot").input_value()=="eight"
    checks+=["JSON download and real file reopening","dirty replacement cancel preserves current record"]
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{'})
    assert "当前观察已保留" in page.locator("#notice").inner_text()
    assert page.locator("#knot").input_value()=="eight"
    page.locator("#sample").select_option("partial")
    page.get_by_role("button",name="核对账目",exact=True).click()
    assert page.locator(".wit").count()==2
    page.screenshot(path=out/"ledger.png")
    page.get_by_role("button",name="反向编码",exact=True).click()
    for id_,n in zip(["P1","P2","P1s1","T1"],[101,29,12,130]):
        page.locator("#n-"+id_).fill(str(n))
    page.get_by_role("button",name="生成对照").click()
    assert "观察与声明相容" in page.locator(".badge").inner_text()
    assert page.locator(".sheet").count()==2
    page.screenshot(path=out/"reverse.png",full_page=True)
    page.locator("#n-T1").fill("131")
    page.get_by_role("button",name="生成对照").click()
    assert "存在冲突" in page.locator(".badge").inner_text()
    checks+=["malformed import preserves record","two full witnesses shown","four reverse encoded cords checked against observations and relations"]
    page.locator("#sample").select_option("raw")
    page.locator("#raw").fill("原样保留 <双轴>")
    page.locator("#raw").press("Tab")
    with page.expect_download() as d:
        page.locator("#save").click()
    d.value.save_as(saved)
    assert json.loads(saved.read_text())["cords"]["P1"][2]["raw"]=="原样保留 <双轴>"
    page.locator("#sample").select_option("layered")
    page.get_by_role("button",name="核对账目",exact=True).click()
    assert "P1s1 = 12" in page.locator(".wit").inner_text()
    checks+=["uninterpreted raw text retained on export","partial and nested relations uniquely recover subsidiary"]
    phone=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    phone.goto(url)
    phone.locator("#visibility").wait_for()
    phone.screenshot(path=out/"mobile.png",full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    phone.get_by_role("button",name="核对账目",exact=True).click()
    assert phone.locator(".wit").count()==2
    phone.locator(".guide summary").click()
    assert phone.locator(".knot-key svg").count()==3
    phone.locator("#file").set_input_files(str(ROOT/"examples/localConflict.json"))
    assert "观察与汇总矛盾" in phone.locator(".result").inner_text()
    phone.get_by_role("button",name="核对账目",exact=True).click()
    assert "101 + 29 = 130" in phone.locator(".wit").inner_text()
    assert "T1 观察为 131" in phone.locator(".wit").inner_text()
    assert "双轴状，数值不明" in phone.locator(".pending-observation").inner_text()
    phone.screenshot(path=out/"v3-mobile-conflict.png",full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
    phone.get_by_role("button",name="反向编码",exact=True).click()
    assert phone.locator("#n-P1s1").input_value()==""
    assert "输入存在冲突" in phone.locator(".compare-card .badge").inner_text()
    assert "观察与汇总矛盾" in phone.locator(".source-verdict").inner_text()
    phone.get_by_role("button",name="生成对照").click()
    assert "未输入" in phone.locator(".compare-card .matrix").inner_text()
    with phone.expect_download() as d:
        phone.locator("#save").click()
    d.value.save_as(saved)
    assert json.loads(saved.read_text())==json.loads((ROOT/"examples/localConflict.json").read_text())
    page.locator("#file").set_input_files(str(saved))
    page.get_by_role("button",name="核对账目",exact=True).click()
    assert "双轴状，数值不明" in page.locator(".pending-observation").inner_text()
    assert "观察与汇总矛盾" in page.locator(".status-title").inner_text()
    page.locator("[data-remove]").click()
    assert "尚未解释" in page.locator(".status-title").inner_text()
    assert page.locator(".group-title").count()==3
    page.locator("#declare").click()
    assert "矛盾" in page.locator(".status-title").inner_text()
    page.locator("#sample").select_option("localReadings")
    page.locator("dialog button[value=replace]").click()
    page.get_by_role("button",name="核对账目",exact=True).click()
    assert "10 组读法" in page.locator(".local-details").inner_text()
    assert "T1 = 130" in page.locator(".local-details").inner_text()
    assert "等待 P1s1 的数值解释" in page.locator(".pending-observation").inner_text()
    assert "完整读法数量未定" in page.locator(".output-box").inner_text()
    page.screenshot(path=out/"v3-desktop-groups.png",full_page=True)
    page.get_by_role("button",name="反向编码",exact=True).click()
    assert page.locator("#n-P1s1").input_value()==""
    assert "原观察的这条声明待解释" in page.locator(".compare-card").inner_text()
    page.locator("#n-P1s1").fill("12")
    page.get_by_role("button",name="生成对照").click()
    assert "输入存在冲突" in page.locator(".compare-card .badge").inner_text()
    assert "有观察尚未解释" in page.locator(".source-verdict").inner_text()
    page.screenshot(path=out/"v3-reverse-hypothesis.png",full_page=True)
    checks+=["review counterexample: independent arithmetic conflict remains visible beside raw mark",
             "unknown cord left empty in reverse encoding; source and proposal verdicts explicit",
             "mobile exported record reopened with identical raw, relations and local conflict",
             "remove/add produces unresolved/conflict transitions",
             "connected readable pair has ten local readings, unconnected readable top cord has one",
             "blocked relation remains pending when a reverse input violates it"]
    assert not errors,errors
    checks+=["390 px view: no horizontal overflow; ledger operable","no browser page errors"]
    report={"browser":browser.version,"checks":checks,"errors":errors,"sizes":[[1440,1000],[390,844]]}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    browser.close()
