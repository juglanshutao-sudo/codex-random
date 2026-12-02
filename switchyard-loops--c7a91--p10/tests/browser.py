"""Exercise the real static app in Chromium. Run from the project root."""
import json, os, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

out=Path(os.getenv("EVIDENCE_DIR","evidence"))
out.mkdir(parents=True,exist_ok=True)
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(Path.cwd())))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
checks=[]
stage=os.getenv("RUN_STAGE","v3")
assert stage in {"v2","v3"}
snapshots={}
def tile_snapshot(page, name, tile):
    value=page.locator(f"[data-tile='{tile}']").aria_snapshot()
    snapshots[name]=value
    return value

def check(label, value):
    assert value,label
    checks.append(label)

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    context=browser.new_context(viewport={"width":1360,"height":900},device_scale_factor=1,reduced_motion="reduce")
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(base)
    page.locator("#board .tile").first.wait_for()
    page.screenshot(path=out/f"{stage}-desktop.png",full_page=True)
    check("First chart displays six target pairs and two fixed tiles",page.locator(".pair").count()==6 and page.locator(".tile.fixed").count()==2)
    if stage=="v3":
        page.locator("#inspect").click()
        check("Trace log lists B-to-G bends in actual travel order",page.locator("#travel-stops button").all_text_contents()==["B1","A1","A2","B2","B3","C3"])
        check("First directed bend enters north and leaves west",page.get_by_role("button",name="Bend 1, tile B1, enter north, leave west").count()==1)
        page.locator("#travel-next").click()
        check("Next bend describes the next tile", "Tile A1" in page.locator("#travel-caption").text_content())
        page.locator("#trace-reverse").click()
        check("Reversing starts at G and reverses both list and edge directions",page.locator("#trace-source option:checked").text_content()=="Port G → B" and page.locator("#travel-stops button").all_text_contents()==["C3","B3","B2","A2","A1","B1"] and page.get_by_role("button",name="Bend 1, tile C3, enter south, leave west").count()==1)
        page.locator("#trace-source").select_option("1")
        check("Isolated loop has a closed four-bend itinerary",page.locator("#travel-stops button").all_text_contents()==["B1","B2","C2","C1"] and "Returns to its starting junction" in page.locator("#travel-caption").text_content())
        page.locator("[data-stop='2']").click()
        check("Jump targets the third bend and retains keyboard focus",page.locator("[data-stop='2']").get_attribute("aria-current")=="step" and page.evaluate("document.activeElement.dataset.stop")=="2")
        page.screenshot(path=out/"v3-trace-log.png")
        page.locator("#trace-reverse").click()
        check("Loop reverses around the same junction",page.get_by_role("button",name="Bend 1, tile C1, enter west, leave south").count()==1)
        page.keyboard.press("Escape")
        check("Trace inspection consumes no moves",page.locator("#moves").text_content()=="0 moves")
        page.locator("[data-port='6']").click();page.locator("#inspect").click()
        check("Direct selection of the far endpoint also opens reverse order",page.get_by_role("button",name="Bend 1, tile C3, enter south, leave west").count()==1)
        page.keyboard.press("Escape")
    check("Accessible tile name exposes both bends of fixed C1", "Fixed tile C1, north to east and south to west" in tile_snapshot(page,"fixed",2))
    check("Accessible tile name exposes both bends of A1 before activation","Flip tile A1, north to west and east to south" in tile_snapshot(page,"before",0))
    page.locator("[data-tile='0']").focus()
    page.keyboard.press("Enter")
    check("Keyboard flip changes the focused tile’s accessible bend pair","Flip tile A1, north to east and south to west" in tile_snapshot(page,"flipped",0) and page.evaluate("document.activeElement.dataset.tile")=="0")
    page.locator("[data-port='0']").click()
    check("The flipped A1 now takes port A away from L","Tracing A → B" in page.locator("#trace-text").text_content())
    page.locator("#undo").click()
    check("Undo restores the accessible pair and its endpoint","north to west and east to south" in tile_snapshot(page,"undo",0) and "Tracing A → L" in page.locator("#trace-text").text_content())
    page.locator("[data-port='10']").click()
    check("Selected endpoint highlights full route and reports its destination",page.locator("#trace-text").text_content().startswith("Tracing K") and page.locator(".port.active").count()==2)
    page.locator(".tile.fixed").first.click(force=True)
    check("Fixed switch is inert",page.locator("#moves").text_content()=="0 moves")
    cell=page.locator("[data-tile='0']")
    cell.focus();page.keyboard.press("ArrowRight")
    check("Arrow navigation advances focus",page.evaluate("document.activeElement.dataset.tile")=="1")
    page.keyboard.press("Space")
    check("Keyboard flips tile",page.locator("#moves").text_content()=="1 move")
    page.reload()
    check("Reload restores the move",page.locator("#moves").text_content()=="1 move")
    page.locator("#undo").click()
    check("Undo restores initial count",page.locator("#moves").text_content()=="0 moves")
    page.locator("#restart").click();page.locator("#cancel").click()
    for i in range(5):
        if i:
            page.locator("#catalog").click();page.locator(f"[data-chart='{i}']").click()
        for step in range(i+2):
            page.locator("#hint").click();page.locator(".tile.hinted").click()
        check(f"Chart {i+1} is solvable at par using UI hints",page.locator("dialog h2").text_content()=="Chart cleared.")
        if i==0:
            page.screenshot(path=out/f"{stage}-complete.png")
            page.locator("#replay-now").click()
            check("Replay opens on initial board",page.locator("#moves").text_content()=="Replay 0 / 2")
            check("Replay begins with B1’s starting orientation","north to west and east to south" in tile_snapshot(page,"replay_start",1))
            page.locator("#hint").click()
            check("Forward replay updates B1’s disabled accessible state","north to east and south to west" in tile_snapshot(page,"replay_forward",1) and "disabled" in snapshots["replay_forward"])
            if stage=="v3":
                page.locator("#inspect").click()
                check("Trace log reflects the replay frame after B1 removes its loop",page.locator("#trace-source option").count()==1)
                page.keyboard.press("Escape")
            page.locator("#undo").click()
            check("Reverse replay restores B1’s starting bends",snapshots["replay_start"]==tile_snapshot(page,"replay_back",1))
            page.locator("#hint").click();page.locator("#hint").click()
            check("Replay reconstructs exact final matching",page.locator("#pair-count").text_content()=="6 / 6 linked" and page.locator("#hint").is_disabled())
            page.locator("#restart").click()
        else: page.keyboard.press("Escape")
    page.locator("#catalog").click();page.locator("#variation").click()
    check("Seeded variation starts fresh",page.locator("#moves").text_content()=="0 moves" and "seed=0" not in page.url)
    page.locator("#share").click();share=page.locator("#share-url").input_value()
    check("Share encodes chart and seed",share==page.url)
    clean=browser.new_context()
    other=clean.new_page();other.goto(share)
    check("Fresh browser opens identical variation",other.locator("#board").inner_html()==page.locator("#board").inner_html())
    other.goto(base+"?chart=2&seed=NaN")
    check("Invalid share address recovers with feedback","Unknown chart address" in other.locator("#notice").text_content())
    other.evaluate("localStorage.setItem('channel-works:loops:v1:0/0','{broken')");other.reload()
    check("Corrupt save recovers",other.locator("#moves").text_content()=="0 moves")
    clean.close()
    mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
    m=mobile.new_page();m.on("pageerror",lambda e:errors.append(str(e)));m.goto(base)
    m.locator(".tile").first.wait_for();m.screenshot(path=out/f"{stage}-mobile.png",full_page=True)
    check("390px layout has no page overflow",m.evaluate("document.documentElement.scrollWidth === innerWidth"))
    m.locator("#manual").tap();check("Touch help opens",m.locator("dialog h2").text_content()=="How to play");m.locator("#dismiss").tap()
    m.locator("[data-port='0']").tap();m.locator("[data-tile='0']").tap()
    check("Touch selection and flip update",m.locator("#moves").text_content()=="1 move" and m.locator("#trace-text").text_content().startswith("Tracing A"))
    if stage=="v3":
        m.locator("#inspect").tap();m.locator("#travel-next").tap()
        check("Phone trace log advances with a tap and fits its viewport", "Bend 2 of" in m.locator("#travel-caption").text_content() and m.locator("dialog").evaluate("(d)=>d.scrollWidth===d.clientWidth"))
        m.screenshot(path=out/"v3-mobile-trace.png");m.locator("#dismiss").tap()
    m.locator("#restart").tap();m.locator("#do-restart").tap()
    check("Restart resets touch session",m.locator("#moves").text_content()=="0 moves")
    check("No uncaught browser errors",errors==[])
    report={"chromium":browser.version,"desktop":[1360,900],"mobile":[390,844],"checks":checks,"errors":errors}
    (out/f"{stage}-browser.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/f"{stage}-accessible.json").write_text(json.dumps(snapshots,indent=2)+"\n")
    browser.close()
server.shutdown()
print(json.dumps(report,indent=2))
