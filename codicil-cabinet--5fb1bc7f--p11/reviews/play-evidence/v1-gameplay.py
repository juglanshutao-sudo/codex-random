"""Execute from extracted V1. Review evidence outputs live beside this script."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright, expect

out=Path(__file__).resolve().parent
proc=subprocess.Popen([sys.executable,"-B","serve.py","--port","0"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,text=True)
try:
    url=proc.stdout.readline().strip().split()[-1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
        page.goto(url)
        expect(page.locator("#title")).to_contain_text("九点")
        page.locator("#casepick").select_option("tide")
        expect(page.locator("#title")).to_have_text("雾线以北")
        def action(a):page.locator(f'[data-action="{a}"]').click()
        def tab(n):page.locator(f'#tabs [data-tab="{n}"]').click()
        def judgment(route, owners):
            tab(2)
            for name, value in zip(["route","o0","o1","o2"],[route,*owners]):
                page.locator(f'[name="{name}"]').select_option(str(value))
            page.get_by_role("button",name="核对并封卷").click()
            action("seal")
        tab(1);page.locator('[data-mark="AAA"]').click()
        tab(0)
        for i,expected in ((1,"梁海"),(4,"留在原处"),(3,"梁海")):
            page.locator(f'[data-open="{i}"]').click()
            expect(page.locator(f"#receipt-{i}")).to_contain_text(expected)
            print(i,expected)
        expect(page.locator(".budget")).to_contain_text("余 0 / 3")
        assert all(page.locator("[data-open]").nth(i).is_disabled() for i in range(page.locator("[data-open]").count()))
        judgment("BAA",[1,2,1]);expect(page.locator("#work h2")).to_have_text("判决成立")
        print("BAA won after all three stamps. Second A conditional did not fire; third A swap -> [1,2,1].")
        page.locator("#files").click()
        with page.expect_download() as dl:action("export")
        tape=out/"v1-tide-finished.json"
        dl.value.save_as(tape)
        page.locator('#dlg [data-action="restart"]').click();action("doRestart")
        expect(page.locator(".budget")).to_contain_text("余 3 / 3")
        judgment("BAB",[1,2,1]);expect(page.locator("#work h2")).to_have_text("判决驳回")
        print("BAB with identical submitted owners rejected; retry from zero worked.")
        page.locator("#files").click();bad=json.loads(tape.read_text())
        bad["events"].append({"kind":"open","clue":0})
        def upload(obj):
            page.locator("#importer").set_input_files({"name":"t.json","mimeType":"application/json","buffer":json.dumps(obj).encode()})
        upload(bad)
        expect(page.locator("#notice")).to_contain_text("结案后")
        upload(json.loads(tape.read_text()));page.locator("#acceptImport").click()
        expect(page.locator("#work h2")).to_have_text("判决成立")
        page.reload();expect(page.locator("#work h2")).to_have_text("判决成立")
        tab(3);page.locator('[data-step="-1"]').click()
        expect(page.locator("#playframe")).to_contain_text("已查 3 件")
        print("Export + reload + corrupted/valid import + backward replay passed.")
        page.set_viewport_size({"width":320,"height":720})
        print("320px actual scrollWidth",page.evaluate("document.documentElement.scrollWidth"))
        tab(0);page.locator("#files").click()
        capped={"case":"watch","version":1,"events":[{"kind":"mark","route":"AA"}]*1500}
        upload(capped);page.locator("#acceptImport").click()
        expect(page.locator("#title")).to_contain_text("九点")
        judgment("BA",[1,2,2])
        expect(page.locator("#notice")).to_contain_text("过长")
        print("1500 ordinary reversible notes accepted; next correct signature cannot seal:",page.locator("#notice").inner_text())
        b.close()
finally:
    proc.terminate();proc.wait()
