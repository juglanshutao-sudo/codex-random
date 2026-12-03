"""Run from V3 root. Investigate a different case/volume and play a losing replay."""
import json,subprocess,sys,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
out=Path(__file__).resolve().parent
proc=subprocess.Popen([sys.executable,"-B","serve.py","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
    url=proc.stdout.readline().strip().split()[-1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
        page.goto(url);expect(page.locator("#title")).to_contain_text("九点")
        def action(name):
            region=page.locator("dialog[open]") if page.locator("dialog[open]").count() else page
            region.locator(f'[data-action="{name}"]:visible').click()
        def seal(route,owners,won):
            page.locator('#tabs [data-tab="2"]').click()
            for name,v in zip(["route","o0","o1","o2"],[route,*owners]):
                page.locator(f'select[name="{name}"]').select_option(str(v))
            page.get_by_role("button",name="核对并封卷").click();action("seal")
            expect(page.locator("#work h2")).to_have_text("判决成立" if won else "判决驳回")
        page.locator("#casepick").select_option("seed");expect(page.locator("#title")).to_contain_text("休眠种")
        page.locator("#files").click();action("newVolume");page.locator("#volumePick").select_option("S83");action("doNewVolume")
        expect(page.locator(".plate-kicker")).to_contain_text("S83")
        for i,x in ((0,"唐满"),(3,"唐满"),(4,"条件落空")):
            page.locator(f'[data-open="{i}"]').click();expect(page.locator(f"#receipt-{i} .reading")).to_contain_text(x)
            print("opened",i,x)
        expect(page.locator(".budget")).to_contain_text("余 0 / 4")
        seal("BBA",[0,2,2],True)
        page.locator("#files").click()
        with page.expect_download() as dl:action("export")
        f=out/"v3-seed-S83.json";dl.value.save_as(f);pack=json.loads(f.read_text())
        assert pack["volume"]=="S83"
        page.keyboard.press("Escape")
        page.locator("#files").click();action("restart");action("doRestart")
        expect(page.locator(".plate-kicker")).to_contain_text("S83")
        seal("BBB",[0,2,2],False)
        page.locator("#files").click()
        page.locator("#importer").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(dict(pack,ruleset="outdated")).encode()})
        expect(page.locator("#notice")).to_be_visible()
        page.locator("#importer").set_input_files(str(f));page.locator("#acceptImport").click()
        expect(page.locator("#work h2")).to_have_text("判决成立")
        page.reload();expect(page.locator(".plate-kicker")).to_contain_text("S83")
        page.locator('#tabs [data-tab="3"]').click();page.locator('[data-step="-1"]').click()
        expect(page.locator("#playframe")).to_contain_text("已查 3 件")
        print("S83 BBA won, same volume restart, BBB lost, actual exported winning save imported/reopened; preseal frame has 3 clues")
        print("Browser",b.version);b.close()
finally:
    proc.terminate();proc.wait()
