"""Exercise the public interface in Chromium. Requires Python Playwright and Chromium."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
import json
import os
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
def run(out):
    out.mkdir(parents=True,exist_ok=True)
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
        tab=browser.new_page(viewport={"width":1280,"height":820}, reduced_motion="reduce",accept_downloads=True)
        errors=[]
        tab.on("pageerror",lambda error: errors.append(str(error)))
        tab.goto("http://127.0.0.1:"+str(server.server_port)+"/index.html")
        tab.locator("[data-pool='0']").wait_for()
        def shot(name):
            tab.screenshot(path=out/(name+".png"),animations="disabled")
        def click(sel):
            tab.locator(sel).click()
        def clickui(name):
            click('[data-ui="'+name+'"]')
        def place(d,p):
            click(f'[data-die="{d}"]');click(f'[data-pool="{p}"]')
        def ship(n):
            click(f'[data-ship="{n}"]')
        def advance():
            click("#end")
            if tab.locator("dialog").is_visible():clickui("advance")
        def save():
            return tab.evaluate("JSON.parse(localStorage.getItem('salt-cairn.shift.v1'))")
        shot("desktop")
        tab.set_viewport_size({"width":320,"height":640})
        assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert tab.locator(".mobile-depart").is_visible()
        shot("narrow")
        tab.set_viewport_size({"width":390,"height":844})
        assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert tab.locator(".mobile-depart").is_visible() and "02 潮末离港" in tab.locator(".mobile-depart").inner_text()
        assert "不占工位" in tab.locator("#guide").inner_text()
        shot("mobile");tab.screenshot(path=out/"mobile-full.png",full_page=True)
        tab.keyboard.press("3")
        assert "注后 6 · 可交 A1" in tab.locator('[data-pool="0"]').inner_text()
        shot("preview-eligible")
        tab.keyboard.press("a")
        assert "失配 A1" in tab.locator('[data-pool="0"]').inner_text()
        shot("preview-risk")
        assert tab.locator('[data-ship="0"]').is_enabled()
        click("#drain");click('[data-pool="0"]')
        assert "释放 6 格" in tab.locator("#feedback").inner_text()
        click("#undo");click("#undo")
        assert not tab.locator('[data-ship="0"]').is_enabled()
        click("#help");tab.keyboard.press("Escape")
        tab.set_viewport_size({"width":1280,"height":820})
        tab.keyboard.press("3");tab.keyboard.press("a");ship(0);place(0,1)
        saved=save();tab.reload();assert save()==saved
        assert "工位已用完" in tab.locator("#guide").inner_text()
        advance();place(2,1);place(0,2);ship(1);advance()
        place(2,1);ship(0);place(0,1);advance()
        place(0,1);place(1,0);ship(1);advance()
        place(1,2);ship(0);place(0,2);advance()
        place(0,2);place(2,1);ship(1);advance()
        place(2,2);ship(0);place(0,1);advance()
        place(0,1);place(1,0);ship(1);advance()
        assert tab.locator("#dialogTitle").inner_text()=="交班结算"
        assert "8 / 8" in tab.locator(".recap").inner_text()
        shot("terminal")
        with tab.expect_download() as exported:clickui("download")
        exported.value.save_as(out/"sample-shift.json")
        record=json.loads((out/"sample-shift.json").read_text())
        assert record==save()
        clickui("playback")
        for i in range(len(record['actions'])):clickui("next")
        assert "140 工分" in tab.locator("#dialogContent").inner_text()
        shot("replay-end")
        click("#close");clickui("receipt");clickui("repeat")
        assert save()["seed"]==record["seed"] and not save()["actions"]
        shot("restart")
        click("#archive");tab.locator("#importer").set_input_files(out/"sample-shift.json");clickui("confirmImport")
        assert save()==record
        click("#undo");assert len(save()["actions"])==len(record["actions"])-1
        click("#archive");tab.locator("#importer").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"format":"salt-cairn/1","seed":"x","actions":[["ship",0]]}'})
        tab.get_by_text("导入失败",exact=False).wait_for()
        assert len(save()["actions"])==len(record["actions"])-1
        click("#close")
        assert not errors, errors
        result={"chromium":browser.version,"seed":record["seed"],"actions":len(record["actions"]),"ships":8,"score":140,"viewports":["1280x820","390x844","320x640"],"pageErrors":errors,"paths":["keyboard selection / allocation","no-commit exact cargo preview","would-break-ready-order warning","drain / undo","rules / escape","two-turn exact blends","reload in progress","terminal","download / parsed JSON","complete step playback","restart seed","import archive","reject invalid archive"]}
        (out/"browser.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(result,ensure_ascii=False))
        browser.close()
    server.shutdown(); server.server_close()

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path,default=ROOT/"evidence");run(parser.parse_args().out)
