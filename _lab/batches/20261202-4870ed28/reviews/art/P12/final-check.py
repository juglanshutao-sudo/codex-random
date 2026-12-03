"""Play 1962 twice and check all three openings against an independent rational probability tree."""
from pathlib import Path
from fractions import Fraction as F
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=next(Path(__file__).resolve().parents[6].glob("pawn-apprentice--*"))
HERE=Path(__file__).parent
initial="BBB...RRR"
def step(board,a,b):
    cells=list(board);cells[b]=cells[a];cells[a]=".";return "".join(cells)
def choices(board,player):
    direction=-1 if player=="R" else 1
    enemy="B" if player=="R" else "R"
    result=[]
    for file in range(3):
        for rank in range(3):
            origin=rank*3+file;next_rank=rank+direction
            if board[origin]!=player or next_rank not in range(3):continue
            for offset in [-1,0,1]:
                column=file+offset
                if column not in range(3):continue
                dest=next_rank*3+column
                if board[dest]==(enemy if offset else "."):result.append((origin,dest))
    return result
middle=step(initial,7,4)
def odds(board,player,trained):
    if "B" in board[6:]:return F(1)
    if "R" in board[:3]:return F(0)
    moves=choices(board,player)
    if trained and board==middle and player=="B":
        moves.remove((2,5))
    if not moves:return F(player=="R")
    values=[odds(step(board,*m),"B" if player=="R" else "R",trained) for m in moves]
    return min(values) if player=="R" else sum(values)/len(values)
ref=[[odds(step(initial,x,x-3),"B",trained) for trained in (False,True)] for x in (6,7,8)]
print("Independent exact probability for R fixed opening, B uniform and R adversarial:",ref)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def play(b,url,phone):
    width,height=(320,730) if phone else (1280,900)
    ctx=b.new_context(viewport={"width":width,"height":height},is_mobile=phone,has_touch=phone,reduced_motion="reduce")
    page=ctx.new_page();errors=[];page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(url);page.set_default_timeout(4500)
    def press(sel):
        loc=page.locator(sel)
        if phone:loc.tap()
        else:loc.focus();page.keyboard.press("Enter")
    def move(i,j):
        for n in [i,j]:press(f'[data-pos="{n}"]')
    def close():press("#closeModal")
    press("#audit");assert [x.replace(" ","") for x in page.locator(".odds b").all_text_contents()]==["1/8","1/8"];close()
    move(7,4); assert "C3→C2" in page.locator("#hint").inner_text()
    page.reload();move(4,0);press("#oracleTab")
    summary=page.locator("#analysis").inner_text()
    assert "3 / 4" in summary and "4 / 4" in summary and "本局剔除" in summary
    press("#inspect")
    for idx,expected in enumerate([("A3","A2"),("A3","B2"),("C3","B2"),("C3","C2")]):
        press(f'[data-route="{idx}"]');coords=page.locator(".route b").all_text_contents()
        assert coords==list(expected)
        if phone:
            last=page.locator('[data-route="3"]').bounding_box();assert last["y"]+last["height"]<=height
    if phone:page.screenshot(path=HERE/"final-phone-route.png")
    close();press("#audit")
    for idx,expected in enumerate(ref):
        press(f'[data-opening="{idx}"]')
        found=[F(s.replace(" ","")) for s in page.locator(".odds b").all_text_contents()]
        assert found==expected
        print(width,"opening",idx+1,found)
        if idx==1:
            rows=page.locator(".audit-table tbody tr").all_inner_texts()
            assert [r.split("\t")[2] for r in rows]==["有珠","有珠","有珠","已剔"]
            print(width,"middle-opening pre/post action table",rows)
            last=page.locator(".audit-table tbody tr").last.bounding_box()
            assert last["y"]+last["height"]<=height
            if not phone:page.screenshot(path=HERE/"final-desktop-audit.png")
    page.locator("#auditFrom").select_option("1")
    press('[data-opening="1"]');assert page.locator(".odds b").all_text_contents()==["1 / 6","1 / 6"]
    close();page.reload();press("#audit")
    assert page.locator("#auditFrom").input_value()=="1"
    close();press("#newRound");press("#seedBtn");page.locator("#seedInput").fill("1962");press("#seedForm button")
    move(7,4);assert "C3→B2" in page.locator("#hint").inner_text()
    print(width,"same seed response after training",page.locator("#hint").inner_text())
    press("#archive");press("[data-history='0']");press("#oracleTab")
    assert "本局学后剩 3 / 4" in page.locator("#analysis").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth")==width and not errors
    print(width,"refresh restores audit and opening; archive retains 4->3; UI errors",errors)
    ctx.close()
with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    print("Browser",browser.version)
    for phone in (False,True):play(browser,f"http://127.0.0.1:{server.server_port}/",phone)
    browser.close();server.shutdown()
