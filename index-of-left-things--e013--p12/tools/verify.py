"""Drive local Chromium, print the booklet and reopen the resulting files."""
import json
import os
import re
import shutil
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"evidence"/os.environ.get("EVIDENCE_STAGE","v2")
OUT.mkdir(exist_ok=True)
DATA=json.loads((ROOT/"story.json").read_text())
ITEMS={o["id"]:o for o in DATA["objects"]}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
report={"routes":[],"crosslinks":[],"mobile":{},"paper":[]}
normalize=lambda s: re.sub(r"\s+","",s)
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    report["browser"]=browser.version
    desktop=browser.new_page(viewport={"width":1360,"height":920},device_scale_factor=1)
    errors=[]
    desktop.on("pageerror",lambda err:errors.append(str(err)))
    for r in DATA["routes"]:
        desktop.goto(url)
        desktop.locator(".route").filter(has_text=r["name"]).click()
        seen=[]
        for n in r["steps"]:
            heading=desktop.locator("h1").inner_text()
            assert heading==ITEMS[n]["name"]
            assert desktop.locator(".prose p").all_inner_texts()==ITEMS[n]["body"]
            seen.append(n+" "+heading)
            if n!="10": desktop.locator(".onward").click()
        desktop.locator(".onward").click()
        assert desktop.url.endswith("index.html#routes")
        report["routes"].append({"route":r["sign"],"read":seen,"return":"#routes"})
    for n,o in ITEMS.items():
        for dest,why in o["refs"]:
            desktop.goto(url+"objects/"+n+".html")
            desktop.locator(".related a").filter(has_text=why).click()
            assert desktop.locator("h1").inner_text()==ITEMS[dest]["name"]
            desktop.go_back()
            assert desktop.locator("h1").inner_text()==o["name"]
            report["crosslinks"].append([n,why,dest])
    desktop.goto(url)
    desktop.screenshot(path=OUT/"desktop-home.png",animations="disabled")
    # Walk tab order from the top without directly focusing a route.
    keylog=[]
    for _ in range(12):
        desktop.keyboard.press("Tab")
        label=desktop.evaluate("document.activeElement.innerText")
        keylog.append(label)
        if "空下来的座位" in label:
            desktop.keyboard.press("Enter");break
    assert desktop.locator("h1").inner_text()=="半张蓝票"
    report["keyboard"]=keylog
    desktop.locator(".onward").click()
    desktop.screenshot(path=OUT/"desktop-read.png",animations="disabled")
    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto(url)
    mobile.screenshot(path=OUT/"mobile-home.png",animations="disabled")
    mobile.locator(".route").filter(has_text="少了一根门框").tap()
    assert mobile.locator("h1").inner_text()=="一把黄铜钥匙"
    mobile.screenshot(path=OUT/"mobile-read.png",animations="disabled")
    mobile.locator(".related a").filter(has_text="门也穿过衣裳吗").tap()
    assert mobile.locator("h1").inner_text()=="缺耳搪瓷杯"
    mobile.go_back()
    mobile.locator(".onward").tap()
    assert mobile.locator("h1").inner_text()=="红蓝两用铅笔"
    report["mobile"]["touch"]=["03","02","back:03","06"]
    for w in [320,390,740,768,1024,1360]:
        desktop.set_viewport_size({"width":w,"height":850})
        for path in ["index.html","objects/09.html"]:
            desktop.goto(url+path)
            assert desktop.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),(w,path)
    report["mobile"]["no_horizontal_overflow"]=[320,390,740,768,1024,1360]
    desktop.goto(url+"paper.html")
    desktop.emulate_media(media="print")
    desktop.evaluate("document.fonts.ready")
    assert desktop.locator(".leaf article").evaluate_all("items=>items.every(item=>item.querySelector('.pnext').nextElementSibling.matches('.seealso'))")
    # Last line of each page must end before its printed footer.
    bounds=desktop.locator(".leaf").evaluate_all("""pages=>pages.map(p=>({content:Math.max(...[...p.children].filter(n=>n.tagName!=='FOOTER').map(n=>n.getBoundingClientRect().bottom)),footer:p.querySelector('footer').getBoundingClientRect().top}))""")
    for i,b in enumerate(bounds):
        assert b["content"]<b["footer"],(i,b)
    desktop.pdf(path=ROOT/"paper.pdf",prefer_css_page_size=True,tagged=True,print_background=True)
    desktop.goto(url)
    assert desktop.get_by_text("纸本 PDF").get_attribute("href")=="paper.pdf"
    assert desktop.request.get(url+"paper.pdf").body().startswith(b"%PDF-")
    assert not errors,errors
    browser.close()
server.shutdown()
def destpage(n):return 1+(int(n)-1)//2
with fitz.open(ROOT/"paper.pdf") as doc:
    assert len(doc)==6
    for i,p in enumerate(doc):
        raw=p.get_text()
        links=p.get_links()
        data=[{"target":l.get("nameddest",l.get("uri")),"page":l["page"]+1 if l.get("page",-1)>=0 else None,"rect":[round(x,1) for x in l["from"]]} for l in links]
        for d in data:
            t=d["target"]
            if t=="contents": assert d["page"]==1
            elif t and t.startswith("o"):assert d["page"]==1+destpage(t[1:])
            else:assert t=="https://directory.eliterature.org/node/5087"
        targets={d["target"] for d in data}
        if i:
            for n,o in ITEMS.items():
                if destpage(n)!=i:continue
                norm=normalize(raw)
                for s in [o["name"],o["voice"],*o["body"]]:
                    assert normalize(s) in norm,(i,n,s[:30])
                assert all("o"+dest in targets for dest,_ in o["refs"])
        else:
            assert {"o"+n for n in ITEMS}.issubset(targets)
            assert "https://directory.eliterature.org/node/5087" in targets
        report["paper"].append({"page":i+1,"size_pt":[round(p.rect.width,1),round(p.rect.height,1)],"links":data})
        if i in (0,4):
            p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(OUT/f"paper-{i+1}.png")
    names=doc.resolve_names()
    assert set(names)=={"contents",*("o"+n for n in ITEMS)},names
    for n in range(1,11,2):
        a,b=names[f"o{n:02d}"],names[f"o{n+1:02d}"]
        assert a["page"]==b["page"] and a["to"][1] > b["to"][1]
    report["named_destinations"]={k:{"page":v["page"]+1,"x":v["to"][0],"y":v["to"][1]} for k,v in names.items()}
fonts=subprocess.check_output(["pdffonts",str(ROOT/"paper.pdf")],text=True)
(OUT/"fonts.txt").write_text(fonts)
for row in fonts.splitlines()[2:]:
    assert re.search(r"\byes\s+yes\s+yes\b",row),row
assert "NotoSerifCJK" in fonts and "NotoSansCJK" in fonts
(OUT/"run.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(f'{len(report["routes"])} complete routes, {len(report["crosslinks"])} links traversed and reversed, touch + keyboard, 6 print pages, {len(names)} distinct PDF anchors, embedded searchable Chinese fonts.')
