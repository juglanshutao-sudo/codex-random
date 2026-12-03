"""Operate the public UI and verify files produced by the browser."""
from pathlib import Path
import argparse, csv, json, re
from xml.etree import ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--out",type=Path,default=Path("replay-output"))
parser.add_argument("--browser",default="/usr/bin/chromium")
args=parser.parse_args()
ev, demo=args.out/"evidence",args.out/"demo"
ev.mkdir(parents=True,exist_ok=True)
demo.mkdir(parents=True,exist_ok=True)
def cell(page,side,x,y):
    obj=page.locator("#"+side)
    size=obj.bounding_box()
    obj.click(position={"x":(x+.5)*size["width"]/12,"y":(y+.5)*size["height"]/12})
def export(page,button,name):
    with page.expect_download() as result:
        page.locator("#"+button).click()
    result.value.save_as(demo/name)
def check_card(path, doc):
    root=ET.parse(path).getroot()
    ns="{http://www.w3.org/2000/svg}"
    for side,fill in [("front","f1"),("back","b1")]:
        layer=root.find(f".//{ns}path[@fill='url(#{fill})']")
        painted={(int(x)//16,int(y)//16) for x,y in re.findall(r"M(\d+),(\d+)h16v16h-16z",layer.get("d"))}
        expected={(x,y) for y,row in enumerate(doc["front"]) for x in range(12)
                  if (row[x]=="1" if side=="front" else row[11-x]=="0")}
        assert painted==expected
    assert "probe-guide" not in path.read_text()
def verify(doc,picks,threading):
    front=["" for _ in range(12)]
    for y in range(12):
        for x in range(12):
            seen=set()
            for p in range(4):
                row=picks[(11-y)*4+p]
                assert row["shuttle"]=="AB"[p%2]
                assert row["direction"]==("L>R" if p<2 else "R>L")
                ends=set(map(int,row["lift_ends_from_left"].split()))
                shafts=set(map(int,row["lift_shafts"].split()))
                for e in range(4):
                    col=x*4+e
                    up=int(row[f"end_{col+1}"])
                    assert up==(col+1 in ends)==(int(threading[col]["shaft"]) in shafts)
                    assert threading[col]["yarn"]=="AB"[e%2]
                    if p%2==e%2:
                        assert up==(p//2==e//2)
                    else:
                        seen.add(e%2 if up else p%2)
            assert len(seen)==1
            front[y]+=str(seen.pop())
    assert front==doc["front"]
    return front

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0), partial(QuietHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.browser)
    pg=browser.new_page(viewport={"width":1440,"height":900},reduced_motion="reduce")
    errors=[]
    pg.on("pageerror",lambda err:errors.append(str(err)))
    pg.goto(url)
    pg.evaluate("document.fonts.ready")
    cell(pg,"front",0,1)
    pg.locator("#mode").select_option("wish")
    cell(pg,"back",11,1)
    assert "1 格冲突" in pg.locator("#conflictbox").inner_text()
    pg.locator("#mode").select_option("erase")
    cell(pg,"back",11,1)
    assert pg.locator("#conflictbox").is_hidden()
    pg.locator("#undo").click()
    assert "1 格冲突" in pg.locator("#conflictbox").inner_text()
    pg.screenshot(path=ev/"conflict.png")
    pg.locator("#mode").select_option("paint")
    pg.locator('[data-brush="0"]').click()
    cell(pg,"front",0,1)
    assert "0 格冲突" in pg.locator("#conflictbox").inner_text()
    pg.locator("#mode").select_option("erase")
    cell(pg,"back",11,1)
    pg.locator("#mode").select_option("paint")
    pg.locator('[data-brush="1"]').click()
    cell(pg,"front",9,1)
    pg.locator("#titlebox").fill("潮汐归舟 · 远星")
    pg.locator("#titlebox").press("Tab")
    pg.locator("#row").fill("8")
    pg.locator("#zoom").click()
    pg.locator("#swap").click()
    assert pg.locator("#front").is_hidden() and pg.locator("#back").is_visible()
    pg.locator("#zoom").click()
    for button,name in [("save","homecoming.foldback.json"),("csvout","lift-plan.csv"),("svgout","postcard.svg"),("threadout","threading.csv")]:
        export(pg,button,name)
    saved=json.loads((demo/"homecoming.foldback.json").read_text())
    assert saved["front"][1][9]=="1" and saved["front"][1][0]=="0"
    pg.locator("#blank").click()
    assert pg.locator("#worktitle").inner_text()=="未题家书"
    with pg.expect_file_chooser() as chooser:
        pg.locator("#open").click()
    chooser.value.set_files(demo/"homecoming.foldback.json")
    pg.wait_for_function("document.getElementById('status').textContent.includes('已打开')")
    pg.reload()
    assert pg.locator("#worktitle").inner_text()==saved["title"]
    pg.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
    pg.wait_for_function("document.getElementById('status').textContent.includes('打开失败')")
    assert pg.locator("#worktitle").inner_text()==saved["title"]
    pg.locator("#file").set_input_files(demo/"homecoming.foldback.json")
    pg.wait_for_function("document.getElementById('status').textContent.includes('已打开')")
    pg.evaluate("window.scrollTo(0,0)")
    pg.screenshot(path=ev/"desktop.png")
    pg.locator("#mode").select_option("inspect")
    cell(pg,"back",2,3)
    assert pg.locator("#front .probe-guide").get_attribute("data-column")=="10"
    pg.locator("#row").fill("8")
    assert pg.locator("#back .probe-guide").get_attribute("data-row")=="8"
    pg.locator("#localprobe").scroll_into_view_if_needed()
    pg.screenshot(path=ev/"desktop-inspect.png")
    check_card(demo/"postcard.svg",saved)
    pg.evaluate("window.print=()=>window.dispatchEvent(new Event('beforeprint'))")
    pg.locator("#print").click()
    assert pg.locator("#pages .page").count()==4
    pg.pdf(path=demo/"weaving-workbook.pdf",prefer_css_page_size=True,print_background=True)
    pg.close()
    mob=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mob.goto(url)
    mob.locator("#file").set_input_files(demo/"homecoming.foldback.json")
    mob.wait_for_function("document.getElementById('status').textContent.includes('已打开')")
    assert mob.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert mob.locator("#faces").get_attribute("data-focus")=="front"
    mob.locator("#frame").select_option("00")
    mob.locator("#quickB").tap()
    def touch_cell(side, local_x, local_y):
        svg=mob.locator("#"+side)
        box=svg.bounding_box()
        cell_width=box["width"]/6
        assert cell_width>=44
        svg.tap(position={"x":(local_x+.5)*cell_width,"y":(local_y+.5)*cell_width})
        return cell_width
    touch_width=touch_cell("front",2,1)
    mob.locator("#swap").tap()
    assert mob.locator("#frame").input_value()=="10"
    mob.locator("#quickA").tap()
    touch_cell("back",3,2)
    mob.locator("#quickmode").select_option("inspect")
    touch_cell("back",3,1)
    assert mob.locator("#front .probe-guide").get_attribute("data-column")=="3"
    assert mob.locator("#back .probe-guide").get_attribute("data-column")=="10"
    assert mob.locator("#row").input_value()=="11"
    assert "经 9–12" in mob.locator("#localprobe").inner_text()
    assert mob.locator(".probeBit").count()==16
    local_lifts=[[int(n) for n in re.findall(r"\d+",line)] for line in mob.locator(".probepick small").all_text_contents()]
    mob.locator(".work").evaluate("e=>e.scrollIntoView({block:'start'})")
    mob.screenshot(path=ev/"mobile-detail.png")
    mob.locator("#row").fill("3")
    assert mob.locator("#frame").input_value()=="11"
    assert mob.locator("#back .probe-guide").get_attribute("data-row")=="3"
    mob.locator(".closeprobe").tap()
    assert mob.locator("#quickmode").input_value()=="paint" and mob.locator("#localprobe").is_hidden()
    mob.locator("#frame").select_option("all")
    mob.locator("#titlebox").fill("潮汐归舟 · 双星")
    mob.locator("#titlebox").press("Tab")
    for button,name in [("quicksave","twin-stars.foldback.json"),("svgout","twin-stars.svg"),("csvout","twin-stars-lifts.csv")]:
        export(mob,button,name)
    mobile_doc=json.loads((demo/"twin-stars.foldback.json").read_text())
    assert mobile_doc["front"][1][2]==mobile_doc["front"][2][2]=="1"
    check_card(demo/"twin-stars.svg",mobile_doc)
    with (demo/"twin-stars-lifts.csv").open() as f:
        mobile_picks=list(csv.DictReader(f))
    for pick in range(41,45):
        row=mobile_picks[pick-1]
        assert row["design_row_bottom_1"]=="11"
        assert [e for e in range(9,13) if int(row[f"end_{e}"])]==local_lifts[pick-41]
        for e in range(9,13):
            if (e-1)%2!=(pick-1)%2: assert int(row[f"end_{e}"])==((e-1)%2==1)
    mob.locator("#blank").tap()
    mob.locator("#file").set_input_files(demo/"twin-stars.foldback.json")
    mob.wait_for_function("document.getElementById('worktitle').textContent.includes('双星')")
    mob.reload()
    assert mob.locator("#worktitle").inner_text()==mobile_doc["title"]
    mob.evaluate("window.scrollTo(0,0)")
    mob.screenshot(path=ev/"mobile-focused.png")
    mob.locator("#zoom").tap()
    mob.evaluate("window.scrollTo(0,0)")
    mob.screenshot(path=ev/"mobile.png")
    compact=browser.new_page(viewport={"width":320,"height":740},has_touch=True,is_mobile=True)
    compact.goto(url)
    compact.locator("#frame").select_option("01")
    width320=compact.locator("#front").bounding_box()["width"]/6
    assert width320>=44 and compact.evaluate("document.documentElement.scrollWidth===innerWidth")
    browser.close()
    assert not errors,errors
server.shutdown()
with (demo/"lift-plan.csv").open() as f: picks=list(csv.DictReader(f))
with (demo/"threading.csv").open() as f: threading=list(csv.DictReader(f))
assert len(picks)==len(threading)==48
front=verify(saved,picks,threading)
report={"flow":["draw","reverse target conflict","erase","undo","resolve conflict","rename","inspect row","flip","download 4 files","new blank","file chooser reopen","reload","invalid file preserves work","render printable workbook","touch: cropped brush, mirror-preserving flip, inspect lifts, save/reopen both faces"],"js_errors":errors,"detail_cell_css_px":{"320":width320,"390":touch_width},"svg_face_cells_checked":576,"probe_fixture":{"row":11,"front_col":3,"back_col":10,"picks":[41,42,43,44],"ends":[9,10,11,12],"local_lifts_checked_against_csv":local_lifts},"shape":[48,48],"crossings_reconstructed":2304,"front_reconstructed":front,"threads_grouped_into_shafts":len(set(r["shaft"] for r in threading)),"touch_viewport":[390,844],"desktop_viewport":[1440,900]}
print(json.dumps(report,ensure_ascii=False,indent=2))
(ev/"browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
