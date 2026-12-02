"""Independently propagate a small torus, then read the browser's difference pixels."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil,sys,json,random,re
from playwright.sync_api import sync_playwright, expect

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

root=Path(sys.argv[1])
cfg=json.loads((root/'examples/worked-plate.json').read_text())
w,h=12,8
rng=random.Random(319)
start=[rng.randrange(2) for _ in range(w*h)]
table=list(range(16));rng.shuffle(table)
marks={0:[0,95],1:[11],2:[23],4:[43,46],6:[94]}
origin=''.join(format(sum(start[i+j]<<j for j in range(4)),'x') for i in range(0,w*h,4))
cfg.update(width=w,height=h,phase=1,origin=origin,rule=table,generation=0,
           strikes=[[n,i] for n,indices in marks.items() for i in indices])
def next_gen(bits,off):
    output=bits[:]
    for y in range(off,h,2):
        for x in range(off,w,2):
            corners=[((y+dy)%h)*w+(x+dx)%w for dy in (0,1) for dx in (0,1)]
            packed=sum(bits[j]<<a for a,j in enumerate(corners))
            for a,j in enumerate(corners):
                output[j]=table[packed]>>a&1
    return output
expected=[]
a=start[:];b=start[:]
for n in range(9):
    for cell in marks.get(n,[]): b[cell]^=1
    expected.append([bi-ai for ai,bi in zip(a,b)])
    a,b=next_gen(a,(n+1)%2),next_gen(b,(n+1)%2)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True)
    page.goto(f'http://127.0.0.1:{server.server_port}')
    page.locator('#file').set_input_files({'name':'p.json','mimeType':'application/json','buffer':json.dumps(cfg).encode()})
    page.get_by_text('Opened session at generation 0000.').wait_for()
    page.locator('#comparison summary').click()
    path=list(range(9))+list(range(7,-1,-1))
    for j,n in enumerate(path):
        if j:page.locator('#compare-next' if j<=8 else '#compare-back').click()
        expected_delta=expected[n]
        plus,minus=expected_delta.count(1),expected_delta.count(-1)
        expect(page.locator('#diff-count')).to_have_text(f'Gen {n:04} · {plus+minus} different · +{plus} / −{minus}')
        x0,x1,y0,y1=map(int,re.findall(r'\d+',page.locator('#diff-area').inner_text()))
        rgb=page.locator('#delta-proof').evaluate("""c=>{let d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;return Array.from({length:d.length/4},(_,i)=>(d[4*i]<<16)+(d[4*i+1]<<8)+d[4*i+2])}""")
        full=[0]*(w*h)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                color=rgb[(y-y0)*(x1-x0+1)+x-x0]
                full[y*w+x]={0x9b3d26:1,0x275779:-1}.get(color,0)
        assert full==expected_delta,(n,full,expected_delta)
        print(f'gen {n}: +{plus}/-{minus}; all {w*h} difference cells agree')
    browser.close()
server.shutdown()
