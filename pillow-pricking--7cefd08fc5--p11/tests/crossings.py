"""Rasterize actual workroom SVGs over the specified crossing. --observe also measures older versions."""
import argparse, functools, http.server, json, shutil, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
parser.add_argument("--observe",action="store_true")
args=parser.parse_args()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=args.root))
threading.Thread(target=server.serve_forever,daemon=True).start()
sample="""async ([x,y])=>{
  const svg=document.querySelector('#drawing svg').cloneNode(true);
  svg.setAttribute('xmlns','http://www.w3.org/2000/svg');
  svg.setAttribute('viewBox',[x-.05,y-.05,.1,.1].join(' '));
  svg.setAttribute('width',100);svg.setAttribute('height',100);
  const img=new Image();
  img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg));
  await img.decode();
  const c=document.createElement('canvas');c.width=c.height=100;
  const g=c.getContext('2d');g.drawImage(img,0,0);
  return Array.from(g.getImageData(50,50,1,1).data).slice(0,3);
}"""
with sync_playwright() as runtime:
    browser=runtime.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}");page.wait_for_selector("#drawing svg")
    cases=[
      ("all / Indigo over Copper","",[8.98,13.2],[68,94,141]),
      ("Copper below Indigo","Copper",[8.98,13.2],[169,173,156]),
      ("Copper above Sage","Copper",[10,14.1333],[171,72,45]),
      ("Indigo above Copper","Indigo",[8.98,13.2],[68,94,141]),
      ("Plum outside site 1 on its incoming route","Plum",[38.76,9.25],[134,76,112])]
    observed=[]
    for case,thread,pt,want in cases:
        page.select_option("#thread",thread)
        rgb=page.evaluate(sample,pt)
        observed.append(dict(case=case,xy=pt,rgb=rgb,expected=want,match=rgb==want))
    assert "bypasses this site" in page.locator("#traceInfo").inner_text()
    print(json.dumps(observed,indent=2))
    browser.close()
server.shutdown()
if not args.observe: assert all(v["match"] for v in observed), "Physical crossing pixels disagree"
