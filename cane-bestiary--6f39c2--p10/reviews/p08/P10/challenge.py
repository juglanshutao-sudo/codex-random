"""Open the live local app, edit on mobile and compare accepted recipes with PNG."""
import functools, io, json, sys
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from PIL import Image
repo=Path(sys.argv[1]); out=Path(__file__).parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
with ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(repo))) as server,sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    p=b.new_page(viewport={"width":375,"height":812});p.goto(f"http://127.0.0.1:{server.server_port}")
    p.locator("#print svg").wait_for()
    p.get_by_role("button",name="III 星鳐").click()
    p.wait_for_function("recipe.id==='ray'")
    p.locator("#node").select_option("pupil");p.locator("#color").fill("#0088ff")
    p.locator("#slice").select_option("2");p.locator("#angle").focus();p.keyboard.press("ArrowRight")
    with p.expect_download() as d:p.locator("#png").click()
    im=Image.open(d.value.path()).convert("RGB")
    count=im.getcolors(im.width*im.height)
    print("mobile width",p.evaluate("document.documentElement.scrollWidth"),"export",im.size,"edited blue pixels",dict((v,k) for k,v in count)[(0,136,255)])
    p.locator("summary").last.click()
    with p.expect_download() as d:p.locator("#save").click()
    saved=json.loads(Path(d.value.path()).read_bytes()); assert saved['nodes']['pupil']['fill']=='#0088ff'
    bad_path=dict(saved,stages=['ink','beak'] if 'beak' in saved['nodes'] else ['milk','ink'])
    p.locator("#open").set_input_files(dict(name='unrelated.json',mimeType='application/json',buffer=json.dumps(bad_path).encode()))
    p.wait_for_timeout(300)
    print("unrelated stages",bad_path['stages'],"accepted",p.locator("#status").inner_text(),"error",p.locator("#error").inner_text())
    r=dict(saved, id='names',title='Cut',root='core',stages=['core_clip','core'],
           layout=[dict(x=300,y=260,r=120,angle=0)],
           nodes={'core':dict(label='shell',fill='#f1a030',children=[dict(ref='core_clip',x=0,y=0,sx=.5,sy=.5,angle=0)]),
                  'core_clip':dict(label='clipping glass',fill='#1166cf',children=[])})
    p.locator("#open").set_input_files(dict(name='names.json',mimeType='application/json',buffer=json.dumps(r).encode()))
    p.wait_for_function("recipe.id==='names'")
    print('DOM count of generated id art_core_clip',p.locator('#print [id="art_core_clip"]').count())
    with p.expect_download() as d:p.locator('#png').click()
    rgb=Image.open(d.value.path()).convert('RGB').getpixel((600,520))
    print("center sample",p.evaluate("Cane.sample(recipe,recipe.root,0,0)"),"actual PNG",rgb)
    print("browser",b.version)
    b.close();server.shutdown()
