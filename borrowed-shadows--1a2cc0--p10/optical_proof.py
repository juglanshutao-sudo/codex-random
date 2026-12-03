"""Render a neutral and three-source contact sheet, and test real Canvas occlusion."""
from pathlib import Path
from threading import Thread
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import argparse
import io
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def serve():
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    return server

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--sheet",type=Path)
    args=ap.parse_args()
    server=serve()
    base=f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":880,"height":430},device_scale_factor=1)
        page.goto(base+"optics.js")
        page.set_content('<style>*{margin:0}</style><canvas id="screen"></canvas>')
        for file in ["optics.js","scenery.js","screen.js"]:page.add_script_tag(url=base+file)
        result=page.evaluate("""() => {
          const screen=Screen.make(document.querySelector("canvas"));
          const lamps=[-50,0,50], shifts=[[0,0],[0,0]];
          const path=new Path2D();path.rect(405,170,55,100);
          const item={z:50,pieces:[{path}]};
          screen.paint([item,item],lamps,shifts);
          return [370,425,450,490,10].map(x=>({x,...screen.sample(x,205)}));
        }""")
        # At depth 50 a lamp displacement +50 shifts the shadow 50 pixels left.
        for row,expected in zip(result,[[0,0,1],[0,1,0],[0,1,0],[1,0,0],[0,0,0]]):
            assert row["blocked"]==expected,row
        print("Duplicate opaque layers: ray masks agree at all five independently chosen points.",result)
        combined=page.evaluate("""() => {
          const screen=Screen.make(document.querySelector("canvas"));
          const path=new Path2D();path.rect(390,130,150,160);
          const item={z:50,pieces:[{path}]};
          screen.paint([item,item],[-50,0,50],[]);
          return [300,370,410,460,510,560].map(x=>screen.sample(x,210));
        }""")
        expected=[[0,0,0],[0,0,1],[0,1,1],[1,1,1],[1,1,0],[1,0,0]]
        colors=[[241,228,227],[236,215,110],[224,75,71],[29,22,36],[66,89,208],[108,219,221]]
        assert [row["blocked"] for row in combined]==expected
        assert [row["rgb"] for row in combined]==colors
        print("Wide opaque double layer: clear, one, two and all three blocked match six calibrated sRGB values.")
        if args.sheet:
            sheet=Image.new("RGB",(880,645))
            for i in range(3):
                for col,lamps in enumerate([[0,0,0],[-58,0,58]]):
                    page.evaluate("""([i,ls])=>{
                      Screen.make(document.querySelector("canvas")).paint(Scenery[i].layers,ls,[]);
                    }""",[i,lamps])
                    image=Image.open(io.BytesIO(page.locator("canvas").screenshot())).resize((440,215),Image.Resampling.LANCZOS)
                    sheet.paste(image,(col*440,i*215))
            args.sheet.parent.mkdir(exist_ok=True);sheet.save(args.sheet)
        browser.close()
    server.shutdown()
