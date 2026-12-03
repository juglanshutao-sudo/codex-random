"""Exercise the actual browser application. Optional: playwright plus Chromium."""
import argparse
import json
import os
from pathlib import Path
import shutil
from subprocess import Popen, PIPE, DEVNULL
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--out",default=str(ROOT/"evidence"))
out=Path(parser.parse_args().out)
out.mkdir(parents=True, exist_ok=True)

def test():
    proc=Popen([os.sys.executable,"-B",str(ROOT/"serve.py"),"--port","0"],stdout=PIPE,stderr=DEVNULL,text=True)
    try:
        url=proc.stdout.readline().strip().split()[-1]
        with sync_playwright() as pw, TemporaryDirectory() as temp:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium") or None, args=["--no-sandbox","--disable-dev-shm-usage"])
            page=browser.new_page(viewport={"width":1440,"height":980},accept_downloads=True)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url);expect(page.get_by_role("heading",name="停在九点十七分")).to_be_visible()
            page.locator("img").evaluate("(el) => el.decode()")
            page.screenshot(path=out/"desktop.png",full_page=True)
            page.get_by_role("button",name="办案手册").click()
            expect(page.get_by_role("dialog")).to_contain_text("条件按本轮开始时判断")
            page.keyboard.press("Escape")
            def tab(n): page.locator(f'#tabs [data-tab="{n}"]').click()
            def click(action): page.locator(f'[data-action="{action}"]').click()
            tab(1)
            page.locator('[data-mark="AA"]').click()
            expect(page.locator('[data-mark="AA"]')).to_have_attribute("aria-pressed","true")
            tab(0);page.get_by_role("button",name="调取铜钥暂存签").click()
            expect(page.locator(".clue.open")).to_contain_text("许岚")
            page.reload()
            expect(page.locator(".budget")).to_contain_text("余 1 / 2 印")
            click("hint");expect(page.locator(".note")).to_contain_text("听写蜡筒")
            page.get_by_role("button",name="调取听写蜡筒").click()
            expect(page.locator(".clue.open").last).to_contain_text("单件赠予")
            expect(page.get_by_role("button",name="调取怀表包布")).to_be_disabled()
            tab(2)
            for name,value in zip(["route","o0","o1","o2"], ["BA","1","2","2"]):
                page.locator(f'[name="{name}"]').select_option(value)
            page.reload();tab(2)
            expect(page.locator('[name="o2"]')).to_have_value("2")
            page.get_by_role("button",name="核对并封卷").click()
            click("seal");expect(page.locator("#work h2")).to_have_text("判决成立")
            page.screenshot(path=out/"verdict.png",full_page=True)
            page.get_by_role("button",name="卷宗管理").click()
            with page.expect_download() as download: click("export")
            f=Path(temp)/"export.json"
            download.value.save_as(f)
            exported=json.loads(f.read_text())
            (out/"watch-replay.json").write_text(json.dumps(exported,ensure_ascii=False,indent=2)+"\n")
            assert len(exported["events"])==5
            page.keyboard.press("Escape");tab(3)
            for _ in range(5):page.locator('[data-step="-1"]').click()
            expect(page.locator("#playframe")).to_contain_text("开卷")
            expect(page.locator("#playframe")).to_contain_text("余 2 印")
            page.locator('[data-step="1"]').click()
            expect(page.locator("#playframe")).to_contain_text("排除 AA")
            page.get_by_role("button",name="卷宗管理").click()
            click("restart");click("doRestart")
            expect(page.locator(".budget")).to_contain_text("余 2 / 2 印")
            tab(2)
            for name,value in zip(["route","o0","o1","o2"], ["AA","1","2","2"]):
                page.locator(f'[name="{name}"]').select_option(value)
            page.get_by_role("button",name="核对并封卷").click();click("seal")
            expect(page.locator("#work h2")).to_have_text("判决驳回")
            page.get_by_role("button",name="卷宗管理").click()
            page.locator("#importer").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b"{}"})
            expect(page.locator("#notice")).to_have_text("无法识别案号。")
            page.locator("#importer").set_input_files(str(f))
            page.get_by_role("button",name="确认导入").click()
            expect(page.locator("#work h2")).to_have_text("判决成立")
            page.locator("#casepick").select_option("tide")
            expect(page.locator("#title")).to_have_text("雾线以北")
            page.set_viewport_size({"width":390,"height":844})
            page.locator(".mobile-holdings summary").click()
            expect(page.locator(".mobile-holdings ul")).to_contain_text("黄铜罗盘路瑛")
            page.locator(".mobile-holdings summary").click()
            page.get_by_role("button",name="调取雾号交接章").click()
            expect(page.locator(".clue.open")).to_contain_text("梁海")
            page.locator("img").evaluate("(el) => el.decode()")
            page.wait_for_function("document.querySelector('#notice').textContent === ''",timeout=8000)
            page.evaluate("scrollTo(0,0)");page.screenshot(path=out/"mobile.png",full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_role("button",name="办案手册").click();page.keyboard.press("Escape")
            page.locator("#casepick").select_option("seed")
            expect(page.locator("#title")).to_have_text("雨庭的休眠种")
            tab(1);expect(page.locator("#work")).to_contain_text("若暖房钥匙由林苓持有")
            page.locator("#casepick").select_option("watch")
            expect(page.locator("#work h2")).to_have_text("判决成立")
            assert not errors,errors
            print("Loopback:",url,"Chromium",browser.version)
            print("Desktop 1440x980; mobile 390x844. Native UI: manual, mark, receipt, reload, hint, budget, draft persistence, submit win/loss, round trace, rewind/advance, restart, export/import with invalid input, 3-case switching, no horizontal overflow or page errors. PASS")
            browser.close()
    finally:
        proc.terminate();proc.wait()

if __name__=="__main__":
    test()
