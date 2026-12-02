import gzip,json,random,subprocess,sys,tempfile,functools
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
def read(f):return json.loads(gzip.decompress(f.read_bytes()))
def replay_check(r):
    # Coordinate-pair simulation, ring enumerated explicitly. No imports from project code.
    palette={}; active={}; excluded=set()
    def put(x,y):
        palette[x,y]=True; active.pop((x,y),None)
        for a,b in [(x+1,y),(x-1,y),(x,y-1),(x,y+1)]:
            if (a,b) in palette:continue
            if 2<=a<148 and 2<=b<178:active.setdefault((a,b),(x,y))
            else:excluded.add((a,b))
    for x,y in r['seeds']: put(x,y)
    x0=min(p[0] for p in palette);x1=max(p[0] for p in palette)
    y0=min(p[1] for p in palette);y1=max(p[1] for p in palette)
    rng=random.Random(r['edition']); n=0; steps=0
    for count,entry in enumerate(r['launches'],1):
        l=max(-15,x0-7); R=min(164,x1+7); t=max(-15,y0-7); b=min(194,y1+7)
        ring=[(u,t) for u in range(l,R)]+[(R,v) for v in range(t,b)]+[(u,b) for u in range(R,l,-1)]+[(l,v) for v in range(b,t,-1)]
        x,y=rng.choice(ring)
        for move in range(r['step_cap']+1):
            if (x,y) in active:
                fate=0
                assert [x,y,*active[x,y]]==r['events'][n]
                put(x,y);n+=1
                x0,x1=min(x0,x),max(x1,x);y0,y1=min(y0,y),max(y1,y)
                break
            if x in (-15,164) or y in (-15,194) or (x,y) in excluded:
                fate=1;break
            if move==r['step_cap']:
                fate=2;break
            dx,dy=[(1,0),(0,1),(-1,0),(0,-1)][rng.getrandbits(2)];x+=dx;y+=dy
        assert entry==[fate,move,x,y],(count,entry,[fate,move,x,y])
        steps+=move
    assert n==len(r['events']) and steps==r['walk_steps']
    print('independent seeded trace replay',r['mask'],len(r['launches']),'launches',steps,'steps',n,'deposits',flush=True)
def call(*args):
    c=[sys.executable,'salt.py',*map(str,args)];p=subprocess.run(c,capture_output=True,text=True)
    print(' '.join(c),'exit',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);return p.returncode
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
out_reports=Path('/workspace/scratch/reviews/P11/review_creative')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);edition=Path('edition-0073').resolve(); rs=[read(f) for f in sorted(edition.glob('*.gz'))]
    for r in rs:replay_check(r)
    (root/'edition').symlink_to(edition)
    assert call('grow','--budget','5','--particles','100','--out',root/'partial')==2
    part=root/'partial';first=read(next(part.glob('01-fault*.gz')))
    assert len(first['events'])==2
    assert call('replay',next(part.glob('01-fault*.gz')),'--out',root/'alone')==0
    for n in ('partial','alone'):
        svg=(root/n/'replay.svg').read_text();assert 'PARTIAL' in svg and '2/100' in svg
        with Image.open(root/n/'replay.png') as im:
            im.load();assert im.size==(1920,648) and im.mode=='RGB' and len(im.getcolors(10**7))>100
        print(n,'PNG',im.size,im.mode,'partial status and target in paired SVG')
    legacy=dict(first);legacy.pop('launches')
    lfile=root/'legacy.gz';lfile.write_bytes(gzip.compress(json.dumps(legacy).encode()))
    assert call('replay',lfile,'--vector-only','--out',root/'legacy')==0
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root));Thread(target=server.serve_forever,daemon=True).start()
    origin=f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for width in (1280,320):
            touch=width==320; page=browser.new_page(viewport={'width':width,'height':820},has_touch=touch)
            errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda q:external.append(q.url) if not q.url.startswith(origin) else None)
            page.goto(origin+'/edition/reader.html')
            def press(sel):
                getattr(page.locator(sel),'tap' if touch else 'click')()
            def txt(sel):return page.locator(sel).inner_text()
            def position(i):
                page.locator('#timeline').fill(str(i))
            for j in [0,1,2]:
                r=rs[j];press(f'#plates button:nth-child({j+1})');page.locator('#mode').select_option('launch')
                for fate in (0,1,2):
                    k=next(k for k,v in enumerate(r['launches'],1) if v[0]==fate)
                    position(k);terminal=r['launches'][k-1];prefix=sum(l[0]==0 for l in r['launches'][:k])
                    assert txt('#outcome')==['Attached','Escaped','Timed out'][fate]
                    assert txt('#travel')==f'{terminal[1]:,} steps' and txt('#terminal')==', '.join(map(str,terminal[2:]))
                    parent=', '.join(map(str,r['events'][prefix-1][2:])) if fate==0 else '—'
                    assert txt('#parent')==parent and f'{prefix:,} deposits visible' in txt('#detail')
                    print('display',width,r['mask'],k,txt('#outcome'),txt('#terminal'),txt('#parent'),txt('#travel'))
                page.locator('#mode').select_option('deposit'); assert txt('#counter').split(' / ')[0]==f'{prefix:,}'
                press('#end');press('#prev')
                assert txt('#counter')=='839 / 840'
                assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
            press('#play');page.wait_for_function('document.querySelector("#play").textContent==="Play"');assert txt('#counter')=='840 / 840'
            page.screenshot(path=out_reports/f'715604eb-reader-{width}.png',full_page=True)
            page.goto(origin+'/alone/reader.html'); assert 'PARTIAL' in txt('#runStatus') and '2/100' in txt('#runStatus')
            page.goto(origin+'/legacy/reader.html'); assert page.locator('#mode option[value="launch"]').evaluate('opt=>opt.disabled')
            assert 'attachment records only' in txt('#detail')
            print('browser',width,'uncaught',errors,'external',external);assert not errors and not external
            page.close()
        browser.close()
    server.shutdown()
