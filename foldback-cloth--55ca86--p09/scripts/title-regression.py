"""Check actual exported text on the SVG card and the first printed PDF page."""
import argparse, json, subprocess, tempfile, unicodedata
from functools import partial
from pathlib import Path
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,default=root)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--baseline",action="store_true")
p.add_argument("--browser",default="/usr/bin/chromium")
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(args.source)))
Thread(target=server.serve_forever,daemon=True).start()
def norm(s):return "".join(unicodedata.normalize("NFKC",s).split())
url=f"http://127.0.0.1:{server.server_port}/"
results={}
with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=args.browser)
    page=browser.new_page()
    page.goto(url)
    titles=["风"*48,"海上来信·"+"WindW"*6+"归舟"*6,"潮汐归舟"]
    for index,title in enumerate(titles):
        page.locator("#titlebox").fill(title)
        page.locator("#titlebox").press("Tab")
        with page.expect_download() as dl:
            page.locator("#svgout").click()
        svg=Path(temp)/"export.svg"
        dl.value.save_as(svg)
        card=browser.new_page()
        card.set_content(svg.read_text())
        card.evaluate("document.fonts.ready")
        measurement=card.evaluate("""() => {
          const texts=[...document.querySelectorAll('svg g > text')];
          const title=texts.filter(t=>t.getBBox().y<50 && t.getAttribute('font-family')!=='sans-serif');
          return title.map(t=>{const r=t.getBBox();return {text:t.textContent,x:r.x,y:r.y,width:r.width,height:r.height};});
        }""")
        card.close()
        assert "".join(t["text"] for t in measurement)==title
        bounds_ok=all(t["x"]>=30 and t["x"]+t["width"]<=568.5 and t["y"]>=0 and t["y"]+t["height"]<=56 for t in measurement)
        page.evaluate("window.print=()=>window.dispatchEvent(new Event('beforeprint'))")
        page.locator("#print").click()
        pdf=Path(temp)/"workbook.pdf"
        page.pdf(path=pdf,prefer_css_page_size=True,print_background=True)
        text=subprocess.check_output(["pdftotext","-f","1","-l","1","-layout",pdf,"-"],text=True)
        in_pdf=norm(title) in norm(text)
        results[str(index)]={"title":title,"glyph_boxes":measurement,"card_bounds_ok":bounds_ok,"full_title_on_pdf_page_1":in_pdf,"pdf_wind_glyphs":text.count("风")}
        if not args.baseline and index==0:
            (args.out/"48-glyph-card.svg").write_bytes(svg.read_bytes())
            subprocess.run(["pdftoppm","-singlefile","-f","1","-scale-to","780","-png",pdf,args.out/"48-glyph-print"],check=True)
    browser.close()
server.shutdown()
(args.out/"title-measures.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(results,ensure_ascii=False))
if args.baseline: assert not results["0"]["card_bounds_ok"] and not results["0"]["full_title_on_pdf_page_1"]
else: assert all(r["card_bounds_ok"] and r["full_title_on_pdf_page_1"] for r in results.values())
