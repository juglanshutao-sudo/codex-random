"""Exercise the normal page via local HTTP. Optionally write the two review images."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--capture", type=Path)
options = parser.parse_args()

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def click_ink(page, hit):
    hit.scroll_into_view_if_needed()
    ink_point = hit.evaluate("""path => {
      const r=path.getBoundingClientRect();
      for(let y=r.top+2;y<r.bottom;y+=2){
        for(let x=r.left+2;x<r.right;x+=2){
          if(document.elementFromPoint(x,y)===path)return [x,y];
        }
      }
    }""")
    assert ink_point is not None
    page.mouse.click(*ink_point)

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with TemporaryDirectory() as tmp, sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for name, width, height in [("desktop",1320,860),("narrow",390,844)]:
        page = b.new_page(viewport={"width":width, "height":height}, accept_downloads=True)
        page.goto(url)
        page.get_by_text("Ready to print · 3 plates").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if options.capture:
            options.capture.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=options.capture/(name+".png"), full_page=True)
        page.get_by_role("button",name="Plate 2, Soundings").click()
        assert page.locator("#proof-name").inner_text() == "Soundings"
        hit = page.locator("#proof [data-kind=charge] path").first
        # Select via the keyboard-equivalent source control; also dispatch an actual ink click.
        page.locator("#layer").select_option("15")
        selection = lambda: page.locator("#source").evaluate("e=>e.value.slice(e.selectionStart,e.selectionEnd)")
        assert selection() == "charge tern or at heart"
        click_ink(page,hit)
        assert selection() == "charge tern or at heart"
        page.get_by_role("button",name="Plate 3, Moon Gate").click()
        halves=page.locator("#proof [data-kind=charge]").last.locator("path")
        assert halves.count()==2
        for half in halves.all():
            click_ink(page,half)
            assert selection()=="charge key counterchanged at heart reversed"
        source = page.locator("#source")
        edited = source.input_value().replace("Soundings", "East Bank").replace("field azure","field azurx")
        source.fill(edited)
        assert page.locator("#export").is_disabled()
        page.get_by_role("button",name="Go to error").click()
        assert selection()=="azurx"
        valid = edited.replace("field azurx","field gules")
        source.fill(valid)
        page.reload()
        assert source.input_value()==valid
        for button,filename in [("save","roll.blz"),("export","roll.svg")]:
            with page.expect_download() as event:
                page.locator("#"+button).click()
            event.value.save_as(Path(tmp)/filename)
        assert (Path(tmp)/"roll.blz").read_text()==valid
        meta=ET.parse(Path(tmp)/"roll.svg").find('{http://www.w3.org/2000/svg}metadata')
        assert meta.text==valid
        source.fill('plate "Scratch"\n  field or')
        page.locator("#open").set_input_files(Path(tmp)/"roll.svg")
        page.get_by_text("Ready to print · 3 plates").wait_for()
        assert source.input_value()==valid
        print(name, "proof click, locate, diagnose, reload, source and atlas export/reopen passed")
        boxes = page.evaluate("""() => {
          const titles=["西海岸联合档案馆与海鸟保护区纹章","北境森林与银月守望者共同体徽章",
                       "W".repeat(18),"M".repeat(18),"Oak", "海".repeat(42)];
          const text=titles.map(t=>'plate "'+t+'"\\n  field vert').join('\\n');
          const holder=document.createElement("div");holder.innerHTML=Blazon.atlas(text);
          document.body.append(holder);
          return [...holder.querySelectorAll("[data-caption]")].map(t=>{
            const b=t.getBBox();return [Math.round(b.x),Math.round(b.x+b.width),t.textContent,t.hasAttribute("textLength")];
          });
        }""")
        assert all(left>=2 and right<=230 for left,right,*_ in boxes),boxes
        assert [b[3] for b in boxes if b[2]=="Oak"]==[False]
        print(name, "wide caption bounds in 232-unit cells",min(b[0] for b in boxes),max(b[1] for b in boxes))
        single_header = page.evaluate("""() => {
          const holder=document.createElement("div");
          holder.innerHTML=Blazon.atlas('plate "Single"\\n  field vert');
          document.body.append(holder);
          return [...holder.querySelectorAll("svg > g > text")].map(t=>{
            const box=t.getBBox();return [box.x,box.y,box.x+box.width,box.y+box.height];
          });
        }""")
        assert len(single_header)==2 and single_header[0][3]<single_header[1][1],single_header
        print(name,"single-plate header line separation",single_header[1][1]-single_header[0][3])
        page.close()
    b.close()
server.shutdown()
