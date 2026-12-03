"""Read and annotate the diptychs, print the set and one marked slip, reopen both."""
import json, re, shutil, subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=root/"evidence/v3"
out.mkdir(exist_ok=True)
items={o["id"]:o for o in json.loads((root/"story.json").read_text())["objects"]}
slips=json.loads((root/"slips.json").read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
note="如果门框属于站里，杯子量出来的那一寸归谁？"
report={"pairs":[],"mobile":[]}
def check_sources(pg,s):
    cards=pg.locator(".deposition")
    for k,(n,index) in enumerate(zip(s["objects"],s["paragraphs"])):
        card=cards.nth(k)
        assert card.locator("h2").inner_text()==items[n]["name"]
        assert card.locator("blockquote").inner_text()==items[n]["body"][index]
        assert f'p{2+(int(n)-1)//2}' in card.locator("small").inner_text()
def compact(s):return re.sub(r"\s+","",s)
def check_pdf(path,expected,note_text=""):
    pages=[]
    with fitz.open(path) as book:
        assert len(book)==len(expected),(len(book),len(expected))
        for page,s in zip(book,expected):
            raw=compact(page.get_text())
            for n,j in zip(s["objects"],s["paragraphs"]):
                for line in (items[n]["name"],items[n]["body"][j]):
                    assert compact(line) in raw,(n,line)
            assert compact(s["prompt"]) in raw and "我的疑问" in raw and compact(note_text) in raw
            assert not page.get_links(),page.get_links()
            pages.append({"page":page.number+1,"width":round(page.rect.width),"height":round(page.rect.height),"quote_sources":s["objects"]})
            if s["id"]=="door":
                page.get_pixmap(matrix=fitz.Matrix(1.4,1.4),alpha=False).save(out/("marked-slip.png" if note_text else "blank-slip.png"))
    fonts=subprocess.check_output(["pdffonts",str(path)],text=True)
    assert all(re.search(r"\byes\s+yes\s+yes\b",s) for s in fonts.splitlines()[2:])
    return pages
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    pg=browser.new_page(viewport={"width":1280,"height":930})
    pg.goto(base)
    pg.locator(".compareentry a").click()
    for s in slips:
        pg.get_by_role("navigation",name="选择纸签").get_by_text(s["name"]).click()
        check_sources(pg,s)
        for n in s["objects"]:
            pg.locator(f'a.readoriginal[href="../objects/{n}.html"]').click()
            assert pg.locator("h1").inner_text()==items[n]["name"]
            pg.locator(".comparelink").click()
            assert pg.locator("h1").inner_text()==s["name"]
        report["pairs"].append([s["id"],s["objects"],"both sources returned"])
    pg.goto(base+"slips/door.html")
    pg.locator("#pencil").fill(note)
    assert "已留" in pg.locator("#save-state").inner_text()
    pg.reload()
    assert pg.locator("#pencil").input_value()==note
    pg.screenshot(path=out/"desktop-slip.png")
    pg.get_by_role("link",name="一颗纽扣").click()
    assert not pg.locator("#pencil").input_value()
    pg.go_back()
    assert pg.locator("#pencil").input_value()==note
    # The button invokes the real print API; use Chromium's PDF backend for artifact capture.
    pg.evaluate("window.addEventListener('beforeprint',()=>document.body.dataset.printRequested='1')")
    pg.locator("#print-one").click()
    assert pg.locator("body").get_attribute("data-print-requested")=="1"
    pg.pdf(path=out/"marked-slip.pdf",prefer_css_page_size=True,print_background=True,tagged=True)
    pg.locator("#pencil").fill("")
    pg.reload()
    assert not pg.locator("#pencil").input_value()
    pg.goto(base+"slips-print.html")
    pg.pdf(path=root/"slips.pdf",prefer_css_page_size=True,print_background=True,tagged=True)
    for width in (320,390):
        mp=browser.new_page(viewport={"width":width,"height":844},is_mobile=True,has_touch=True)
        mp.goto(base+"objects/03.html")
        mp.locator(".jumprefs").tap()
        mp.locator(".comparelink").tap()
        check_sources(mp,slips[1])
        assert mp.evaluate("document.documentElement.scrollWidth==innerWidth")
        mp.screenshot(path=out/f"mobile-{width}-slip.png")
        mp.locator("#pencil").fill(note)
        mp.locator("#pencil").blur()
        mp.locator("a.readoriginal").nth(1).tap()
        assert mp.locator("h1").inner_text()=="缺耳搪瓷杯"
        mp.go_back()
        assert mp.locator("#pencil").input_value()==note
        report["mobile"].append([width,"03→门的衣裳→02→批注恢复"])
        mp.close()
    silent=browser.new_page(java_script_enabled=False)
    silent.goto(base+"slips/door.html")
    check_sources(silent,slips[1])
    assert silent.get_by_text("请在打印后手写批注。").is_visible()
    assert silent.locator("#pencil").is_hidden()
    assert silent.request.get(base+"slips.pdf").body().startswith(b"%PDF-")
    browser.close()
server.shutdown()
report["blank_pdf"]=check_pdf(root/"slips.pdf",slips)
report["marked_pdf"]=check_pdf(out/"marked-slip.pdf",[slips[1]],note)
report["annotation"]="reload, per-slip isolation, clear and reload, printed note matched"
(out/"slips-run.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("Three sheets, six source quotations, six round trips, two mobile widths, no-script reading, per-slip notes, three blank A5 pages + one annotated A5 page reopened.")
