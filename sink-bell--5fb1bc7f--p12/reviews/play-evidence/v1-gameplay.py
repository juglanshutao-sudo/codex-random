"""Execute from the extracted V1. Browser exercises distinct routes & input methods."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright, expect

out=Path(__file__).resolve().parent
proc=subprocess.Popen([sys.executable,"-u","-B","serve.py","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    url=proc.stdout.readline().strip().split()[-1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
        page.goto(url)
        expect(page.locator("#title")).to_have_text("双站起拍")
        def pick(s):page.locator("#coins").get_by_role("button",name="投 "+s+"，").click()
        def beats(n):expect(page.locator("#beat")).to_contain_text("已演 "+str(n)+" /")
        def seq(word):
            for i,s in enumerate(word,1):
                pick(s);beats(i)
        pick("B");expect(page.locator("#result")).to_contain_text("失手")
        page.locator("#undo").click();beats(0);seq("AB")
        expect(page.locator("#result")).to_contain_text("通关");page.locator("#next").click()
        expect(page.locator("#title")).to_have_text("桥上休止")
        seq("ACBB");expect(page.locator("#result")).to_contain_text("通关")
        page.locator("#next").click();expect(page.locator("#title")).to_have_text("逆行四响")
        seq("CBAAB");expect(page.locator("#result")).to_contain_text("铃谱正确")
        print("CBAAB wrong board:", page.locator("#result").inner_text(),page.locator("#ledger").inner_text().splitlines())
        page.locator("#restart").click();beats(0);seq("CBD")
        page.locator("#tapes summary").click()
        with page.expect_download() as dl:page.locator("#save").click()
        tape=out/"v1-three-beat.json";dl.value.save_as(tape)
        page.locator("#restart").click();beats(0)
        pack=json.loads(tape.read_text())
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(dict(pack,moves=["C","C"])).encode()})
        expect(page.locator("#notice")).to_contain_text("用尽");beats(0)
        page.locator("#file").set_input_files(str(tape));beats(3)
        page.locator("#replay").click();page.locator("#nextFrame").click()
        print("replay",page.locator("#frame").inner_text())
        page.reload();beats(3)
        pick("D");beats(4);pick("A");expect(page.locator("#result")).to_contain_text("通关")
        page.locator("#next").click();expect(page.locator("#title")).to_have_text("守夜终曲")
        coin=page.locator("#coins").get_by_role("button",name="投 C，")
        coin.focus();page.keyboard.press("Enter");beats(1)
        focused=page.evaluate("document.activeElement.tagName + ' ' + (document.activeElement.textContent||'').slice(0,35)")
        print("focus after keyboard C =",repr(focused))
        assert focused.startswith("BODY")
        page.keyboard.press("Tab")
        print("first Tab after rerender =",page.evaluate("document.activeElement.outerHTML.slice(0,140)"))
        page.locator("#hint").click();expect(page.locator("#notice")).to_contain_text("可尝试 A");print("prefix C hint =",page.locator("#notice").inner_text())
        page.locator("#coins").get_by_role("button",name="投 A，").focus()
        page.keyboard.press("Enter");beats(2)
        page.keyboard.press("Enter")
        beats(2)
        print("second consecutive Enter leaves 2/6 although the same A still has stock; A,A is the solution")
        for i,s in enumerate("AEDC",3):
            pick(s);beats(i)
        expect(page.locator("#result")).to_contain_text("通关")
        expect(page.locator("#gate")).to_contain_text("全站烧通")
        print("B loss, undo, AB win, ACBB win, equal-score wrong-board failure, CBDDA win, CAAEDC win, restart/replay/reload/import all exercised")
        b.close()
finally:
    proc.terminate();proc.wait()
