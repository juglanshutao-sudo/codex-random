"""Run with the application directory as cwd. Uses a real Chromium browser."""
import argparse
import json
import threading
import sys
sys.dont_write_bytecode=True
from preview import snapshot
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

arg=argparse.ArgumentParser()
arg.add_argument("--chromium",default="/usr/bin/chromium")
arg.add_argument("--url",default=None)
arg.add_argument("--evidence",type=Path,default=Path("evidence"))
cfg=arg.parse_args()
cfg.evidence.mkdir(parents=True,exist_ok=True)
if not cfg.url:
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    server=ThreadingHTTPServer(("127.0.0.1",31714), QuietHandler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    cfg.url="http://127.0.0.1:31714/"
report={}
errors=[]
def click_move(page,i):
    page.locator(f'[data-cell="{i}"]').click()
    assert page.locator("#place").is_enabled()
    page.locator("#place").click()
def start(page,mode):
    page.locator("#new").click()
    page.locator(f'input[value="{mode}"]').check()
    page.locator("#start").click()
def scores(page):
    return [int(page.locator(i).inner_text()) for i in ("#red-score","#blue-score")]
def assert_width(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
def track(page):
    page.on("pageerror",lambda e:errors.append(str(e)))

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=cfg.chromium,headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1280,"height":900},device_scale_factor=1,locale="zh-CN")
    track(page)
    page.goto(cfg.url); page.evaluate("document.fonts.ready")
    assert scores(page)==[18,18]
    page.locator("#rules").click()
    assert page.locator("#rules-dialog").is_visible()
    page.keyboard.press("Escape")
    page.locator('[data-cell="0"]').focus()
    page.keyboard.press("ArrowRight");page.keyboard.press("Enter")
    assert page.locator("#place").inner_text()=="落子 B1"
    page.locator('[data-cell="22"]').click()
    assert scores(page)==[17,18] and '18→17' in page.locator('#board-score').inner_text()
    page.locator("#place").click()
    page.wait_for_function("document.querySelector('#time').textContent.includes('第 02 手')")
    report["cpuReply"]=page.locator("#time").inner_text()
    page.locator("#undo").click()
    assert scores(page)==[18,18] and "初始" in page.locator("#time").inner_text()
    start(page,"local")
    page.locator("#audit summary").click()
    opening=snapshot(page)
    page.locator('[data-cell="26"]').click()
    projected=snapshot(page)
    assert projected["score"]==[27,8] and projected["regionCount"]==3 and projected["e1"]=='1'
    assert "9 格从青席转为朱席" in page.locator("#preview").inner_text()
    assert page.locator(".corner-change").count()==9 and page.locator(".stone.ghost").count()==1
    assert "18→27" in page.locator("#board-score").inner_text()
    assert_width(page)
    page.screenshot(path=cfg.evidence/"desktop.png",animations="disabled",full_page=True)
    page.locator('[data-zone="1"]').click()
    assert page.locator(".masked").count()==40 and page.locator(".stone.ghost").count()==1
    page.locator("#sources summary").click()
    assert set(page.locator("#sources details p").inner_text().split("、"))=={"F1","F2","F3"}
    assert "朱席 F4 · 3 票" in page.locator("#sources").inner_text()
    report["F4Source"]=page.locator("#sources").inner_text()
    page.locator('[data-zone="1"]').click()
    page.locator("#lines").click()
    assert page.locator("#beams line").count()==0 and page.locator("#lines").inner_text()=="视线 · 关"
    page.locator("#lines").click()
    assert page.locator("#beams line").count()>0 and page.locator("#lines").inner_text()=="视线 · 开"
    page.locator("#cancel").click()
    assert snapshot(page)==opening and page.locator(".corner-change").count()==0
    page.locator('[data-cell="26"]').click();page.keyboard.press("Escape")
    assert snapshot(page)==opening
    page.locator('[data-cell="26"]').click();page.locator("#place").click()
    actual=snapshot(page)
    assert actual==projected and not page.locator(".stone.ghost").count()
    page.locator('[data-cell="22"]').click()
    page.locator("#prev").click()
    assert snapshot(page)==opening and page.locator("#turn-label").inner_text()=="REPLAY"
    page.locator("#live").click();assert snapshot(page)==actual
    click_move(page,22)
    page.locator("#prev").click()
    assert snapshot(page)==actual and "9 格从青席转为朱席" in page.locator("#preview").inner_text()
    page.evaluate("scrollTo(0,0)")
    page.screenshot(path=cfg.evidence/"replay.png",animations="disabled",full_page=True)
    page.locator("#live").click()
    page.locator("#undo").click()
    report["F4"]={"projectedScore":projected["score"],"committedScore":actual["score"],
                  "regionCount":actual["regionCount"],"changedCells":page.locator(".corner-change").count(),
                  "ownershipRaysVotesAndLedgerEqual":projected==actual,"cancelEscapeAndHistoryRestored":True}
    page.reload()
    assert "第 01 手" in page.locator("#time").inner_text()
    start(page,"local")
    draw=[0,48,2,46,7,41,14,34,16,32,15,33]
    checkpoints=[scores(page)]
    for i in draw:
        page.locator(f'[data-cell="{i}"]').click()
        projected=snapshot(page);page.locator("#place").click()
        assert snapshot(page)==projected
        checkpoints.append(scores(page))
    assert page.locator("#turn").inner_text()=="双方和棋" and scores(page)==[12,12]
    page.locator("#audit summary").click()
    assert page.locator("#turn-label").inner_text()=="FINAL RESULT"
    report["drawProjectedPositionsMatching"]=12
    report["drawAudit"] = page.locator("#zones").inner_text()
    page.evaluate("scrollTo(0,0)")
    page.screenshot(path=cfg.evidence/"ending.png",animations="disabled",full_page=True)
    for ply in reversed(range(12)):
        page.locator("#prev").click()
        assert scores(page)==checkpoints[ply]
        assert page.locator("#place").is_hidden()
    for ply in range(1,13):
        page.locator("#next").click()
        assert scores(page)==checkpoints[ply]
    assert page.locator("#turn").inner_text()=="双方和棋"
    page.reload(); assert page.locator("#turn").inner_text()=="双方和棋"
    # Two-ply tactical study: compare the same live position's alternatives.
    start(page,"local")
    for i in [47,0,12,41,20,7,6,34,46,33]: click_move(page,i)
    variations=[]
    for target,expected in [(32,-7),(29,7)]:
        page.locator(f'[data-cell="{target}"]').click()
        page.locator("#reply summary").click()
        page.wait_for_function("document.querySelector('#variation').textContent.includes('最佳终局')")
        prediction=page.locator("#variation").inner_text()
        response=int(page.locator("#variation").get_attribute("data-move"))
        if target==32:
            page.locator("#cancel").click()
        else:
            page.evaluate("scrollTo(0,0)")
            page.screenshot(path=cfg.evidence/"tactical.png",animations="disabled",full_page=True)
            selectedScore=scores(page)
            page.locator("#place").click()
            assert scores(page)==selectedScore
            click_move(page,response)
            assert scores(page)[0]-scores(page)[1]==expected
        import re
        totals=list(map(int,re.search(r'朱 (\d+) ／ 青 (\d+)',prediction).groups()))
        assert totals[0]-totals[1]==expected
        variations.append({"candidate":target,"response":response,"prediction":prediction,"differential":expected})
    report["twoAlternatives"]=variations
    # Play a whole live CPU match, then check the reload and two-ply undo.
    start(page,"cpu")
    for k in range(6):
        i=page.locator('.cell[aria-label*="空格"]').first.get_attribute("data-cell")
        click_move(page,int(i))
        expected=f"第 {2*k+2:02d} 手"
        page.wait_for_function("text=>document.querySelector('#time').textContent.includes(text)",arg=expected)
    report["cpuFinal"]={"result":page.locator("#turn").inner_text(),"score":scores(page)}
    assert '胜' in report["cpuFinal"]["result"] or report["cpuFinal"]["result"]=="双方和棋"
    page.reload(); assert scores(page)==report["cpuFinal"]["score"]
    page.locator("#undo").click(); assert "第 10 手" in page.locator("#time").inner_text()
    report["replayScoreCheckpoints"]=checkpoints
    page.evaluate("localStorage.setItem('shadow-quorum.v1',JSON.stringify({moves:[8],mode:'local'}))")
    page.reload(); assert scores(page)==[18,18] and page.locator("#storage").is_visible()
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,locale="zh-CN",reduced_motion="reduce")
    track(mobile)
    mobile.goto(cfg.url)
    start(mobile,"local")
    mobile.locator('[data-cell="26"]').tap()
    mobile.evaluate("scrollTo(0,0)")
    mobile.wait_for_timeout(350)
    assert "18→27" in mobile.locator("#board-score").inner_text() and scores(mobile)==[27,8]
    for selector in ["#board-score","#place","#cancel","#lines"]:
        box=mobile.locator(selector).bounding_box()
        assert box["y"]+box["height"] <= 844,(selector,box)
    mobile.screenshot(path=cfg.evidence/"mobile.png",animations="disabled")
    assert_width(mobile)
    mobile.locator("#place").tap()
    assert "第 01 手" in mobile.locator("#time").inner_text() and scores(mobile)==[27,8]
    mobile.set_viewport_size({"width":320,"height":680});assert_width(mobile)
    mobile.locator("#rules").tap(); assert mobile.locator("#rules-dialog").is_visible()
    mobile.locator('#rules-dialog [data-close]').last.tap()
    report["browser"]=browser.version; report["viewports"]=["1280×900","390×844","320×680"]
    report["pageErrors"]=errors
    assert not errors
    browser.close()
print(json.dumps(report,ensure_ascii=False,indent=2))
