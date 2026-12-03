"""From the project root: python tests/browser.py [evidence_dir]. Needs Chromium and Playwright."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import csv, io, json, os, sys
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"evidence"
OUT.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}"
errors=[]
def collect(page):
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("response",lambda r:errors.append(f"{r.status}: {r.url}") if r.status>=400 else None)
def shot(page,name):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=OUT/name)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--disable-dev-shm-usage"])
        page=b.new_page(viewport={"width":1280,"height":860})
        collect(page);page.goto(url)
        expect(page.locator(".star-time")).to_have_text("1:49.00")
        expect(page.locator("#card")).to_contain_text("蛙泳 → 仰泳")
        shot(page,"desktop.png")
        for idx,wanted in enumerate(["+1.00 秒","+2.00 秒","+1.50 秒","+2.50 秒"]):
            btn=page.locator("[data-card]").nth(idx);btn.focus();btn.press("Enter")
            expect(page.locator(".metric")).to_have_text(wanted)
            expect(btn).to_have_attribute("aria-pressed","true")
        page.locator("#choose").click()
        expect(page.locator("#starter-inputs input")).to_have_count(1)
        page.locator("#starter-inputs input").first.check()
        page.locator("#starter-form button.primary").click()
        expect(page.locator(".starfoot")).to_contain_text("教练已确认")
        page.reload();expect(page.locator(".starfoot")).to_contain_text("教练已确认")
        with page.expect_download() as download: page.locator("#export").click()
        download.value.save_as(OUT/"sample-cards.csv")
        rows=list(csv.DictReader(io.StringIO((OUT/"sample-cards.csv").read_text("utf-8-sig"))))
        assert len(rows)==20 and sum(r["类型"]=="缺席卡" for r in rows)==16
        assert set(r["登记候补编号"] for r in rows)=={"E05"}
        assert any(r["调动"]=="蛙泳 → 仰泳" for r in rows)
        page.evaluate("window.print=()=>window.didPrint=true");page.locator("#print").click()
        assert page.evaluate("window.didPrint")
        page.emulate_media(media="print")
        expect(page.locator("#printout section")).to_have_count(5)
        page.pdf(path=OUT/"sample-cards.pdf",prefer_css_page_size=True,print_background=True)
        page.emulate_media(media="screen")
        page.locator("#edit").click()
        page.locator("#limit").select_option("0");page.locator("#setup-form button.primary").click()
        expect(page.locator(".benchline")).to_contain_text("缺席可覆盖 0/4")
        expect(page.locator(".metric")).to_have_text("缺 1 棒")
        page.locator("#edit").click()
        page.locator("#upload").set_input_files(ROOT/"examples/winter-meet.csv")
        expect(page.locator("#eligible input")).to_have_count(6)
        expect(page.locator("#eligible input:checked")).to_have_count(0)
        for box in page.locator("#eligible input").all():box.check()
        page.locator("#limit").select_option("2");page.locator("#setup-form button.primary").click()
        expect(page.locator(".benchline")).to_contain_text("4/4")
        page.locator("#edit").click();page.locator("#raw").fill("bad input")
        page.locator("#setup-form button.primary").click();expect(page.locator("#draft-error")).to_contain_text("表头")
        page.locator("#close").click();expect(page.locator(".star-time")).to_have_text("1:49.00")
        page.locator("#edit").click();page.locator("#course").select_option("LCM")
        page.locator("#setup-form button.primary").click()
        expect(page.locator(".empty")).to_contain_text("无法排满")
        phone=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,reduced_motion="reduce")
        collect(phone);phone.goto(url);phone.locator("[data-card]").nth(1).tap()
        expect(phone.locator("#card")).to_contain_text("程澈 · A01 缺席");shot(phone,"mobile.png")
        phone.locator("#edit").tap();expect(phone.locator("#setup")).to_be_visible()
        shot(phone,"mobile-settings.png")
        # Apply the independent review fixture through the same import & eligibility workflow.
        page.locator("#edit").click();page.locator("#course").select_option("SCM")
        page.locator("#limit").select_option("1")
        page.locator("#meet-title").fill("同分首发演练")
        page.locator("#upload").set_input_files(ROOT/"examples/tied-starters.csv")
        expect(page.locator("#eligible input")).to_have_count(7)
        for box in page.locator("#eligible input").all():box.check()
        page.locator("#setup-form button.primary").click()
        page.locator("#choose").click();expect(page.locator("#starter-inputs input")).to_have_count(2)
        candidates=page.locator("#starter-inputs .candidate")
        expect(candidates.nth(0)).to_contain_text("最差 0.70 秒")
        expect(candidates.nth(1)).to_contain_text("最差 0.60 秒")
        expect(candidates.nth(0).locator(".candidate-bench")).to_contain_text("鄂 · E")
        expect(candidates.nth(1).locator(".candidate-bench")).to_contain_text("安 · A")
        expect(candidates.nth(1).locator(".losses")).to_contain_text("F +0.60")
        page.locator("#starter-inputs input").nth(1).check()
        shot(page,"compare-starters.png")
        page.locator("#starter-form button.primary").click()
        assert [t.split(" · ")[0] for t in page.locator(".lane small").all_text_contents()]==list("FEBC")
        expect(page.locator(".options").first.locator("tbody tr").nth(1)).to_contain_text("0.60")
        with page.expect_download() as picked:page.locator("#export").click()
        picked.value.save_as(OUT/"tied-selected.csv")
        picked_rows=list(csv.DictReader(io.StringIO((OUT/"tied-selected.csv").read_text("utf-8-sig"))))
        assert [r["队员编号"] for r in picked_rows[:4]]==list("FEBC")
        assert set(r["缺席编号"] for r in picked_rows[4:])==set("FEBC")
        assert max(int(r["增时(百分秒)"]) for r in picked_rows[4:])==60
        assert page.locator("#printout section").first.locator("tr td:nth-child(2)").all_text_contents()==list("FEBC")
        page.reload()
        assert [t.split(" · ")[0] for t in page.locator(".lane small").all_text_contents()]==list("FEBC")
        assert set(r["最大增时(百分秒)"] for r in picked_rows)=={"60"}
        assert set(r["合计增时(百分秒)"] for r in picked_rows)=={"140"}
        expect(page.locator("#printout")).to_contain_text("最差增时 0.60 秒")
        page.emulate_media(media="print")
        expect(page.locator("main")).not_to_be_visible()
        expect(page.locator("#printout section").last).to_be_visible()
        page.pdf(path=OUT/"tied-selected.pdf",prefer_css_page_size=True,print_background=True)
        page.emulate_media(media="screen")
        phone.locator("#meet-title").fill("同分首发演练")
        phone.locator("#upload").set_input_files(ROOT/"examples/tied-starters.csv")
        expect(phone.locator("#eligible input")).to_have_count(7)
        for box in phone.locator("#eligible input").all():box.check()
        phone.locator("#setup-form button.primary").tap();phone.locator("#choose").tap()
        phone.locator("#starter-inputs input").nth(1).tap()
        expect(phone.locator(".candidate").nth(1)).to_contain_text("最差 0.60 秒")
        shot(phone,"compare-mobile.png")
        phone.locator("#starter-form button.primary").tap()
        expect(phone.locator(".benchline")).to_contain_text("安 · A")
        # Bound the live UI to four rows and jump to the last page of a 40-person complete tie.
        page.locator("#edit").click()
        csv_text=(ROOT/"examples/tied-starters.csv").read_text().splitlines()[0]+"\n"+"\n".join(
            f"{i:02d},队员{i:02d},SCM,50,111,111,111,111,规模演练" for i in range(40))
        page.locator("#upload").set_input_files({"name":"large.csv","mimeType":"text/csv","buffer":csv_text.encode()})
        expect(page.locator("#eligible input")).to_have_count(40)
        for box in page.locator("#eligible input").all():box.check()
        page.locator("#setup-form button.primary").click();page.locator("#choose").click()
        expect(page.locator("#starter-inputs input")).to_have_count(4)
        page.locator("#lineup-page").fill("548340");page.locator("#jump-lineups").click()
        expect(page.locator("#starter-hint")).to_contain_text("2193357–2193360")
        page.locator("#starter-inputs input").last.check();page.locator("#starter-form button.primary").click()
        assert [t.split(" · ")[0] for t in page.locator(".lane small").all_text_contents()]==["39","38","37","36"]
        page.locator("#choose").click()
        expect(page.locator("#lineup-page")).to_have_value("548340")
        expect(page.locator("#starter-inputs input").last).to_be_checked()
        b.close()
finally:server.shutdown()
assert not errors,errors
print(json.dumps({"desktop":"1280x860","mobile":"390x844, touch, reduced motion","viewport_overflow":False,"page_errors":errors,"cases":"keyboard all four cards; selectable fastest lineup / persisted confirmation; actual 20-row CSV download; print click and 5-section PDF; 0/2 reserve limits; file upload + eligibility; invalid draft recovery; foreign course empty; touch selection and settings; mobile plus desktop risk comparisons; FEBC selection/costs/CSV/PDF/refresh; jump to last of 2,193,360 tied lineups"},ensure_ascii=False,indent=2))
