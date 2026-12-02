"""Operate the indexed palette and command history, then independently decode a real export."""
import argparse
import sys
sys.dont_write_bytecode = True
from browser import (ROOT, Path, ThreadingHTTPServer, Quiet, functools, threading,
                     sync_playwright, read_project, verify_export, download, point, tempfile, json)

def update_color(page,i,hex_color):
    page.locator(".swatch").nth(i-1).click()
    page.locator("#edit-ink").click()
    assert page.get_by_role("dialog",name=f"Edit ink {i:02}").is_visible()
    page.locator("#ink-hex").fill(hex_color)
    page.locator("#apply-ink").click()
    page.wait_for_function("!document.querySelector('#ink-dialog').open")
    assert page.locator("#hex").inner_text() == hex_color.upper()

def open_file(page,path,name):
    page.locator("#file").set_input_files(path)
    page.wait_for_function("name => document.querySelector('h1').textContent === name",arg=name)

def run(out):
    examples=out/"examples";evidence=out/"evidence"
    for folder in (examples,evidence):folder.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as temp, ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=ROOT)) as server, sync_playwright() as w:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=w.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        context=browser.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
        p=context.new_page();errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        url=f"http://127.0.0.1:{server.server_port}";p.goto(url)
        p.evaluate("document.fonts.ready")
        original=ROOT/"examples/ember-study.flip.json";open_file(p,original,"Ember study")
        baseline=json.loads(original.read_text())
        assert p.locator("#undo").is_disabled()
        board=p.locator("#board")
        p.get_by_role("button",name="Mist ink").click()
        p.mouse.move(*point(board,4,1));p.mouse.down()
        p.mouse.move(*point(board,17,1),steps=6);p.mouse.up()
        probe=Path(temp)/"check.flip.json"
        drawn=read_project(p,probe)
        assert drawn["frames"][0]["pixels"][44:58]==[8]*14
        p.locator("#undo").click()
        assert read_project(p,probe)==baseline and p.locator("#undo").is_disabled()
        p.keyboard.press("Control+Shift+z")
        assert read_project(p,probe)==drawn
        p.keyboard.press("Control+z")
        print("PASS one undo restores a 14-cell multi-event drag; keyboard redo restores it exactly.")
        p.locator(".swatch").nth(3).click();p.locator("#edit-ink").click()
        impact=sum(f["pixels"].count(4) for f in baseline["frames"])
        used=sum(4 in f["pixels"] for f in baseline["frames"])
        assert p.locator("#ink-impact").inner_text()==f"{impact} cells use this ink across {used} frames."
        p.locator("#ink-hex").fill("oops")
        p.locator("#apply-ink").click()
        assert p.locator("#ink-dialog").is_visible()
        p.keyboard.press("Escape")
        assert read_project(p,probe)==baseline
        for i,c in [(3,"#377680"),(4,"#68BFB1"),(5,"#D8F1BE")]:
            update_color(p,i,c)
        assert p.locator("#redo").is_disabled()
        p.locator("#undo").click()
        assert p.locator("#hex").inner_text()==baseline["palette"][5]
        p.locator("#redo").click()
        assert p.locator("#hex").inner_text()=="#D8F1BE"
        p.locator("#rename").click();p.locator("#dialog-input").fill("Lunar moth");p.locator("#dialog-ok").click()
        p.locator("#copy").click();p.locator("#hold").fill("4002");p.locator("#hold").press("Enter")
        p.locator("#drop").click();p.locator("#undo").click()
        assert p.locator("#hold").input_value()=="4002"
        p.locator("#undo").click();assert p.locator("#hold").input_value()=="180"
        p.locator("#undo").click()
        clean=examples/"lunar-moth.flip.json"
        final=read_project(p,clean)
        assert final["name"]=="Lunar moth" and final["frames"]==baseline["frames"]
        assert final["palette"][3:6]==["#377680","#68BFB1","#D8F1BE"]
        touches=sum(v in [3,4,5] for f in final["frames"] for v in f["pixels"])
        print(f"PASS three palette edits recolored {touches} indexed cells across {used} nonblank frames; all 8960 indices and seven durations preserved.")
        print("PASS invalid hex blocked, Escape preserved palette, branched redo cleared, frame insertion/deletion, timing and palette edits reversible.")
        p.locator("#new").click();open_file(p,clean,"Lunar moth")
        assert read_project(p,probe)==final and p.locator("#undo").is_disabled()
        package=examples/"lunar-moth-atlas.zip";download(p,"#export",package)
        verify_export(final,package)
        p.locator(".swatch").nth(3).click()
        # Verify the rendered pixels on all frames independently using the saved indices.
        for i,f in enumerate(final["frames"]):
            p.locator(".frame").nth(i).click()
            for slot in (3,4,5):
                if slot not in f["pixels"]:continue
                j=f["pixels"].index(slot)
                color=board.evaluate("(c,p)=>Array.from(c.getContext('2d').getImageData(p[0],p[1],1,1).data)",[j%40,j//40])
                assert color==[int(final["palette"][slot][n:n+2],16) for n in (1,3,5)]+[255]
        p.locator(".frame").first.click()
        p.locator("#play").click();p.wait_for_function("document.querySelector('#stage-frame').textContent !== 'FRAME / 01'")
        p.locator("#play").click();p.locator(".frame").first.click()
        p.mouse.move(2,2);p.screenshot(path=evidence/"v3-desktop.png",animations="disabled")
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True)
        m=mobile.new_page();m.on("pageerror",lambda e:errors.append(str(e)));m.goto(url);open_file(m,clean,"Lunar moth")
        m.locator(".frame").nth(1).tap();m.locator(".swatch").nth(3).tap();m.locator("#edit-ink").tap()
        m.locator("#ink-hex").fill("#61C0AF");m.locator("#apply-ink").tap()
        m.locator("#undo").tap();assert m.locator("#hex").inner_text()=="#68BFB1"
        m.locator("#redo").tap();assert m.locator("#hex").inner_text()=="#61C0AF"
        m.evaluate("window.scrollTo(0,0)")
        assert m.evaluate("document.documentElement.scrollWidth===innerWidth")
        m.screenshot(path=evidence/"v3-mobile.png",full_page=True,animations="disabled")
        # Reopening creates a clean baseline. Undoing all outstanding edits
        # should allow replacement, while an unapplied retained edit must prompt.
        m.locator("#undo").tap();m.locator("#new").tap()
        assert m.locator("h1").inner_text()=="Untitled clip"
        b=m.locator("#board");b.focus()
        for i in range(41):
            b.press("Enter")
            if i==39:b.press("ArrowDown")
            elif i<39:b.press("ArrowRight")
        for _ in range(40):m.keyboard.press("Control+z")
        assert m.locator("#undo").is_disabled()
        m.locator("#new").click()
        assert m.get_by_role("dialog",name="Replace this clip?").is_visible()
        m.keyboard.press("Escape")
        remaining=read_project(m,probe)
        assert sum(v!=0 for v in remaining["frames"][0]["pixels"])==1
        assert not errors, errors
        print("PASS reopen, rendered RGB verification per used slot and frame, live playback, mobile recolor/undo/redo; zero uncaught page errors.")
        print("PASS 40-step history bound, dirty replacement safeguard, undo back to saved baseline.")
        browser.close();server.shutdown()

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path);args=parser.parse_args()
    if args.out:run(args.out)
    else:
        with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))
