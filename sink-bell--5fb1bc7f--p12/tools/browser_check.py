"""Optional browser acceptance: saves two real gameplay frames and a JSON log."""
import argparse, json, os, shutil, sys, tempfile, threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game import read_book
from serve import handler

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--chromium",default=shutil.which("chromium"))
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),handler(read_book()))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    logs=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=args.chromium,args=["--no-sandbox","--disable-dev-shm-usage"],headless=True)
        ctx=b.new_context(viewport={"width":1280,"height":900},accept_downloads=True)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        url=f"http://127.0.0.1:{server.server_port}/"
        page.goto(url)
        expect(page.locator("#title")).to_have_text("双站起拍")
        def pick(site,beat):
            page.locator("#coins").get_by_role("button",name="投 "+site+"，").click()
            expect(page.locator("#beat")).to_contain_text("已演 "+str(beat)+" /")
        page.locator("#rulesOpen").click();expect(page.locator("#rules")).to_be_visible()
        page.keyboard.press("Escape");expect(page.locator("#rules")).not_to_be_visible()
        pick("B",1);expect(page.locator("#result")).to_contain_text("失手")
        page.locator("#undo").click();expect(page.locator("#beat")).to_contain_text("已演 0")
        page.locator("#coins button").first.focus();page.keyboard.press("Enter")
        expect(page.locator("#beat")).to_contain_text("已演 1")
        pick("B",2);expect(page.locator("#result")).to_contain_text("通关")
        page.locator("#next").click();expect(page.locator("#level")).to_have_value("bridge")
        logs.append("duet: rules open/Escape, B fails 0 vs 1, undo, keyboard A then B wins, next")
        page.locator("#level").select_option("counter");expect(page.locator("#title")).to_have_text("逆行四响")
        for i,s in enumerate("CBD",1):pick(s,i)
        expect(page.locator("#summary")).to_contain_text("入汇 1")
        page.screenshot(path=args.out/"desktop.png",animations="disabled")
        page.locator("#tapes summary").click()
        with page.expect_download() as dl:page.locator("#save").click()
        tape=json.loads(Path(dl.value.path()).read_text())
        assert tape["moves"]==list("CBD")
        page.reload();expect(page.locator("#beat")).to_contain_text("已演 3")
        page.locator("#restart").click();expect(page.locator("#beat")).to_contain_text("已演 0")
        page.locator("#tapes summary").click()
        page.locator("#file").set_input_files({"name":"real.json","mimeType":"application/json","buffer":json.dumps(tape).encode()})
        expect(page.locator("#notice")).to_contain_text("重算了 3 拍")
        page.locator("#replay").click()
        for _ in range(3):page.locator("#nextFrame").click()
        expect(page.locator("#frame")).to_contain_text("第 3 拍")
        page.locator("#prevFrame").click();expect(page.locator("#frame")).to_contain_text("第 2 拍")
        bad=dict(tape,rules="bad")
        page.locator("#file").set_input_files({"name":"wrong.json","mimeType":"application/json","buffer":json.dumps(bad).encode()})
        expect(page.locator("#notice")).to_contain_text("指纹")
        expect(page.locator("#beat")).to_contain_text("已演 3")
        pick("D",4);pick("A",5);expect(page.locator("#result")).to_contain_text("通关")
        logs.append("counter: CBD → desktop 1280×900; export, reload, reset, reimport, replay frame 3/2, reject wrong signature atomically, DA wins")
        phone=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
        page=phone.new_page();page.goto(url)
        page.locator("#level").select_option("vigil");expect(page.locator("#title")).to_have_text("守夜终曲")
        # Select station directly from the map; the score desk stacks vertically.
        page.locator("#map").get_by_role("button",name="向 C 投币").tap()
        expect(page.locator("#beat")).to_contain_text("已演 1")
        page.screenshot(path=args.out/"mobile.png",animations="disabled")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        for i,s in enumerate("AAEDC",2):pick(s,i)
        expect(page.locator("#result")).to_contain_text("通关")
        expect(page.locator("#gate")).to_contain_text("全站烧通")
        page.locator("#restart").click();expect(page.locator("#beat")).to_contain_text("已演 0")
        page.locator("#hint").click();expect(page.locator("#notice")).to_contain_text("可尝试 C")
        logs.append("vigil: mobile 390×844, tap map C → 4 sink chips; AAEDC wins, burn gate passes; reset, hint C; no horizontal overflow")
        for surface, word, image in ((ctx, "EEED", "gate-loss-desktop.png"),
                                     (phone, "EEEB", "gate-win-mobile.png")):
            page=surface.new_page()
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url)
            page.locator("#level").select_option("embers")
            expect(page.locator("#title")).to_have_text("余烬双门")
            for i,s in enumerate(word,1):
                pick(s,i)
            outcome=page.locator("#result").inner_text()
            gate=page.locator("#gate").inner_text()
            assert page.locator("#music .actual.hit").count()==4
            assert page.locator("#ledger tr").count()==4
            if word=="EEED":
                assert "库存符合候选 2" in gate and "未烧站：B、C、D、E" in outcome
                assert "失手" in outcome
            else:
                assert "库存符合候选 1" in gate and "全站烧通" in gate and "通关" in outcome
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=args.out/image,animations="disabled",full_page=surface==phone)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.locator("#tapes summary").click()
            with page.expect_download() as gate_download:
                page.locator("#save").click()
            saved=Path(gate_download.value.path()).read_bytes()
            page.locator("#restart").click()
            expect(page.locator("#beat")).to_contain_text("已演 0")
            page.locator("#file").set_input_files({"name":word+".json","mimeType":"application/json","buffer":saved})
            expect(page.locator("#result")).to_have_text(outcome)
            expect(page.locator("#gate")).to_have_text(gate)
            logs.append(word+" → "+outcome+" "+gate+"；下载后重开、再读入得到相同终局。")
        assert not errors,errors
        results=dict(browser=b.version,viewport_desktop=[1280,900],viewport_mobile=[390,844],seed="none; deterministic fixed levels",actions=logs,page_errors=errors)
        (args.out/"browser.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
        b.close()
    server.shutdown();server.server_close()
if __name__=="__main__":main()
