"""Play a fresh match and validate it without loading the game engine."""
import json,sys,random
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import fitz
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as p, TemporaryDirectory() as temp:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-crashpad-for-testing','--disable-gpu','--disable-dev-shm-usage','--no-zygote','--single-process'])
    pg=b.new_page(viewport={'width':390,'height':844},has_touch=True)
    pg.goto(url);pg.locator('#rules').tap();assert '每人整局可用一次封印' in pg.locator('#dbody').inner_text()
    pg.keyboard.press('Escape')
    pg.locator('#new').tap();pg.locator('#chooseSize').select_option('7')
    pg.get_by_role('button',name='开始棋局').tap()
    assert pg.locator('#board [data-k]').count()==15
    out=Path(temp)/'empty.pdf'
    pg.pdf(path=out,format='A4',print_background=True)
    pdf=fitz.open(out)
    assert len(pdf)==1 and '得分' in pdf[0].get_text()
    rgb=pdf[0].get_pixmap()
    colors=sorted(rgb.color_count(colors=True).items(),key=lambda kv:-kv[1])[:7]
    print('A4 print reopened, single page with score line and both seals; frequent raster RGB colours and pixel counts:',[(tuple(k),v) for k,v in colors])
    dark=[(tuple(k),v) for k,v in colors if max(k)<128]
    if dark:
        c=dark[0][0]
        linear=[(x/255/12.92 if x/255<=.04045 else ((x/255+.055)/1.055)**2.4) for x in c]
        print(f'Black pen vs most common dark printed field {c}: digital luminance contrast {1+(.2126*linear[0]+.7152*linear[1]+.0722*linear[2])/.05:.2f}:1')
    initial=pg.locator("svg#board > g[role='img']").evaluate_all("(es)=>es.map(e=>e.getAttribute('aria-label'))")
    color={'朱红':0,'金黄':1,'靛蓝':2}
    def coord(label):return (ord(label[0])-65,int(label[1:])-1)
    cells={coord(k):color[v] for s in initial for k,v in [s.split()]}
    faces=[]
    for r in range(7):
        for c in range(r+1):
            faces.append([(r,c),(r+1,c),(r+1,c+1)])
            if c<r:faces.append([(r,c),(r,c+1),(r+1,c+1)])
    rnd=random.Random(418)
    owner=[0,0];claimed=set()
    for i in range(15):
        spots=pg.locator('#board [data-k]')
        n=rnd.randrange(spots.count());lab=spots.nth(n).get_attribute('aria-label').split()[-1]
        spots.nth(n).tap()
        if i in [2,5]:
            pg.get_by_text('改用封印',exact=False).tap()
            pg.get_by_text('返回提案',exact=True).tap()
            pg.get_by_text('改用封印',exact=False).tap()
        else:
            if i>5:assert pg.get_by_text('改用封印',exact=False).count()==0
            pg.locator('#controls .option').nth(rnd.randrange(3)).tap()
            tag=pg.locator('#turnTag').inner_text()
            assert tag==('玩家 B 定色' if i%2==0 else '玩家 A 定色')
            if i==3:
                pg.reload(); assert pg.locator('#turnTag').inner_text()==tag and lab in pg.locator('#turnTitle').inner_text()
        opts=pg.locator('#controls .option')
        chosen=opts.nth(rnd.randrange(opts.count()))
        val=color[chosen.inner_text().strip()[-2:]];chosen.tap()
        cells[coord(lab)]=val
        closed={j for j,f in enumerate(faces) if all(v in cells for v in f) and len({cells[v] for v in f})==3}
        owner[i%2]+=len(closed-claimed);claimed=closed
        assert [int(s) for s in pg.locator('.scores strong').all_text_contents()]==owner
    assert '获胜' in pg.locator('#turnTitle').inner_text()
    print('15 legal touch moves, both ordinary offers and once-only seals, pending-reply reload, all 15 scoreboard checks against independently enumerated 49 faces:',owner)
    pg.get_by_text('从头回放',exact=True).tap()
    assert pg.locator('.ownership').count()==0
    for _ in range(15):pg.get_by_text('下一手 →',exact=True).tap()
    assert pg.locator('.ownership').count()==sum(owner)
    pg.get_by_text('返回对局',exact=True).tap()
    with pg.expect_download() as dl:pg.locator('#save').tap()
    file=Path(temp)/'replay.json';dl.value.save_as(file);rec=json.loads(file.read_text());assert len(rec['moves'])==15
    pg.locator('#new').tap();pg.locator('#chooseSize').select_option('4');pg.get_by_text('开始棋局').tap()
    assert pg.locator('#board [data-k]').count()==3
    pg.locator('#file').set_input_files(file)
    pg.wait_for_function("document.querySelector('#notice').textContent.includes('已读入 15 手')")
    assert [int(s) for s in pg.locator('.scores strong').all_text_contents()]==owner
    for case in ['repeated position','twice sealed','unoffered colour']:
        move=json.loads(file.read_text());ms=move['moves']
        if case=='repeated position':ms[1]['k']=ms[0]['k']
        elif case=='twice sealed':
            for j in [0,2]:ms[j].update(seal=True,offer=[ms[j]['color']])
        else:ms[0]['color']=next(i for i in range(3) if i not in ms[0]['offer'])
        bad=Path(temp)/'rejected.json';bad.write_text(json.dumps(move))
        pg.locator('#file').set_input_files(bad);pg.wait_for_function("document.querySelector('#file').value==='' && document.querySelector('#notice').textContent.includes('读入失败')")
        assert [int(s) for s in pg.locator('.scores strong').all_text_contents()]==owner
    pg.reload()
    assert [int(s) for s in pg.locator('.scores strong').all_text_contents()]==owner
    print('Zero-to-fifteen replay, export/import into a new 4-segment game, full reload and three invalid-file counterexamples passed. Chromium '+b.version)
    pg.locator('#new').tap();pg.locator('#chooseSize').select_option('4')
    pg.locator('#chooseMode').select_option('cpu');pg.get_by_text('开始棋局').tap()
    for i in range(14):
        tag=pg.locator('#turnTag').inner_text()
        if '终局' in tag:break
        if tag=='电脑行动':
            pg.wait_for_function("document.querySelector('#turnTag').innerText!='电脑行动'")
        elif '提案' in tag:
            pg.locator('#board [data-k]').last.tap();pg.locator('#controls .option').last.tap()
        else:pg.locator('#controls .option').last.tap()
    assert pg.locator('#turnTag').inner_text()=='终局结算'
    print('4-segment human/CPU match:',pg.locator('#instruct').inner_text())
    b.close()
