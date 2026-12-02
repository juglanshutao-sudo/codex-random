from tempfile import TemporaryDirectory
from pathlib import Path
import json,math,subprocess,sys,xml.etree.ElementTree as ET
import threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
from playwright.sync_api import sync_playwright
def cli(g,depth,*args,fail=False):
    r=subprocess.run([sys.executable,"-B","sprigtrace.py",str(g),"-d",str(depth),*map(str,args)],text=True,capture_output=True)
    assert r.returncode==(2 if fail else 0),r.stderr
    return r.stderr.strip() if fail else json.loads(r.stdout)
def svg_lines(path):
    root=ET.parse(path).getroot()
    return [tuple(float(v) for p in el.attrib["points"].split() for v in p.split(",")) for el in root.iter() if el.tag.endswith("polyline")]
def nearest(points,q):
    # Orthogonal distance when projection is on the segment; endpoint distance elsewhere.
    x,y=q
    ds=[]
    for ax,ay,bx,by in points:
        dx,dy=bx-ax,by-ay
        if (x-ax)*dx+(y-ay)*dy<0: dist=math.hypot(ax-x,ay-y)
        elif (x-bx)*dx+(y-by)*dy>0: dist=math.hypot(bx-x,by-y)
        else: dist=abs(dx*(ay-y)-dy*(ax-x))/math.hypot(dx,dy)
        ds.append(dist)
    return [j+1 for j,d in enumerate(ds) if abs(d-min(ds))<=1e-8]
with TemporaryDirectory() as td, sync_playwright() as p, ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    root=Path(td)
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for width,n,depth,num in [(1100,"fork",0,2),(390,"fen-plume",4,128),(960,"wind-comb",6,170)]:
        context=browser.new_context(viewport={"width":width,"height":800},has_touch=width==390,is_mobile=width==390)
        page=context.new_page()
        g=Path("examples",n+".sprig");svg=g.with_suffix(".svg")
        page.goto(f'http://127.0.0.1:{server.server_port}/{svg.as_posix()}')
        points=svg_lines(svg)
        ax,ay,bx,by=points[num-1]
        x,y=(ax+bx)/2,(ay+by)/2
        css=page.locator("svg").evaluate("(s,p)=>{let q=new DOMPoint(...p).matrixTransform(s.getScreenCTM());return [q.x,q.y]}",[x,y])
        if width==390: page.touchscreen.tap(*css)
        else: page.mouse.click(*css)
        read=page.locator("#pick-readout").text_content()
        _,qx,qy=read.split()
        q=tuple(map(float,(qx,qy)))
        hit=cli(g,depth,"--at",qx,qy)
        ties=nearest(points,q)
        sel=hit["selection"]
        assert hit["hit"]["ties"]==ties and sel["number"]==ties[-1]
        original=cli(g,depth,"--stroke",sel["number"])["selection"]
        assert sel==original
        print(n,width,"pointer requested",num,"read",read,"ties",ties,"winner",sel["number"],"lineage",[(h["line"],h["column"]) for h in sel["ancestry"]])
        page.locator("svg").focus();page.keyboard.press("Shift+ArrowRight")
        after=page.locator("#pick-readout").text_content().split()
        assert abs(float(after[1])-q[0]-10)<.0011
        if n=="fen-plume":
            print("mobile viewport CSS units, SVG width, visual scale, readout CSS size",page.evaluate("()=>[innerWidth,document.documentElement.getBoundingClientRect().width,visualViewport.scale,getComputedStyle(document.querySelector('#pick-readout')).fontSize]"))
            page.screenshot(path="/tmp/reviewstudio-34ba124d/gallery-click.png")
        context.close()
    f=Path("examples/fork.sprig")
    joint=svg_lines(f.with_suffix(".svg"))[0][-2:]
    c=cli(f,0,"--at",*joint,"--radius",0)
    assert c["hit"]["ties"]==[1,2,3] and c["selection"]["number"]==3
    print("fork junction at zero radius",c["hit"],c["selection"]["site"])
    g=root/"coincident.sprig"
    g.write_text("axiom [A]B\nrule A -> F\nrule B -> F\nheading 0\n")
    coincident=cli(g,1,"--at",400,373,"--radius",0)
    assert coincident["hit"]["ties"]==[1,2] and coincident["selection"]["site"]=="3:11"
    print("coincident",coincident["hit"],coincident["selection"]["site"],coincident["selection"]["ancestry"])
    miss=cli(g,1,"--at",50,40,"--radius",1,fail=True)
    print("empty-space diagnostic",miss)
    g=root/"winter-willow-with-long-windblown-branches.sprig"
    g.write_text("axiom F\n")
    out=root/"title.svg"
    cli(g,0,"-o",out)
    doc=ET.parse(out)
    heading=next(el for el in doc.iter() if el.tag.endswith("text") and el.get("y")=="98")
    heading.set("id","reviewTitle")
    doc.write(root/"measure.svg",encoding="utf-8")
    x,w=map(float,subprocess.check_output(["inkscape",str(root/"measure.svg"),"--query-id=reviewTitle","--query-x","--query-width"],stderr=subprocess.DEVNULL).split())
    print("title lines",list(heading.itertext()),"Inkscape x,width,right",x,w,x+w)
    assert x>=32 and x+w<=768
    browser.close();server.shutdown()
