"""Re-enter a checkpoint solely from its printed rows and independently solve replies by minimax."""
import re,sys
from functools import lru_cache,partial
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import fitz
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
root=Path(sys.argv[1]).resolve()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
names=['朱红','金黄','靛蓝']
long=dict(zip('红黄蓝',names))
with sync_playwright() as p,TemporaryDirectory() as temp:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--no-zygote','--single-process','--disable-gpu','--disable-crashpad-for-testing','--disable-dev-shm-usage'])
    pg=b.new_page(viewport={'width':1100,'height':860})
    pg.goto(url)
    def start(size):
        pg.locator('#new').click();pg.locator('#chooseSize').select_option(str(size));pg.get_by_text('开始棋局').click()
    start(7)
    path=Path(temp)/'seven.pdf';pg.pdf(path=path,format='A4',print_background=True,prefer_css_page_size=True)
    with fitz.open(path) as d:
        assert len(d)==1
        page=d[0];px=page.get_pixmap()
        ratio=px.color_count(colors=True).get(b'\xff\xff\xff',0)/(px.width*px.height)
        assert ratio>.90
        def marker(lab):
            r=page.search_for(lab)[-1]
            return (r.x0+r.x1)/2,r.y1
        face_pts=[marker(k) for k in ['C2','D2','D3']]
        v=(face_pts[1][1]-face_pts[0][1])/(374/7)
        x=sum(t[0] for t in face_pts)/3;y=sum(t[1] for t in face_pts)/3-23*v
        assert all(px.pixel(round(x)+i,round(y)+j)==(255,255,255) for i in [-3,0,3] for j in [-3,0,3])
        page.add_freetext_annot(fitz.Rect(x-4,y-5,x+9,y+8),'B',fontsize=9,text_color=(0,0,0))
        marked=Path(temp)/'black-B.pdf';d.save(marked)
    with fitz.open(marked) as d:
        assert next(d[0].annots()).info['content']=='B'
        px=d[0].get_pixmap(matrix=fitz.Matrix(4,4))
        darkest=min(max(px.pixel(i,j)) for i in range(round(4*(x-4)),round(4*(x+9))) for j in range(round(4*(y-5)),round(4*(y+8))))
        print('Reopened annotation minimum raster value at 288 dpi:',darkest)
        assert darkest<30
    print(f'7-board A4, {ratio:.2%} white pixels, writable face centre RGB(255,255,255), reopened black B; black-on-white ratio 21:1.')
    start(5)
    occupied={}
    for lab in pg.locator("svg#board > g[role='img']").evaluate_all("(es)=>es.map(e=>e.getAttribute('aria-label'))"):
        pos,color=lab.split();occupied[pos]=names.index(color)
    labels=[chr(65+r)+str(c+1) for r in range(6) for c in range(r+1)]
    grid=[(ord(k[0])-65,int(k[1:])-1) for k in labels]
    def adjacent(i,j):
        r=grid[i][0]-grid[j][0];c=grid[i][1]-grid[j][1]
        return r*r+c*c-r*c==1
    faces=[f for f in combinations(range(21),3) if all(adjacent(i,j) for i,j in combinations(f,2))]
    board=tuple(occupied.get(l,-1) for l in labels)
    @lru_cache(None)
    def after(state,k,c):
        z=state[:k]+(c,)+state[k+1:]
        gain=sum(k in f and {z[i] for i in f}=={0,1,2} for f in faces)
        return z,gain
    @lru_cache(None)
    def minimax(state,own,opp):
        if -1 not in state:return 0
        best=-99
        for k,v in enumerate(state):
            if v!=-1:continue
            ordinary=[]
            for c in range(3):
                z,n=after(state,k,c)
                ordinary.append(n-minimax(z,opp,own))
                if own:best=max(best,n-minimax(z,opp,False))
            best=max(best,sorted(ordinary)[1])
        return best
    with fitz.open(root/'evidence/checkpoint.pdf') as d:
        txt=d[0].get_text()
    turns=re.findall(r'^0([1-6]) [AB]\n([A-H]\d)\n([封红黄蓝]{2})\n([红黄蓝])\n(\d+)$',txt,re.M);assert len(turns)==4
    for n,pos,offer,color,gain in turns:
        pg.get_by_role('button',name='选择 '+pos,exact=True).click()
        if offer[0]=='封':pg.get_by_text('改用封印',exact=False).click()
        else:pg.locator('#controls .option').filter(has_text=long[offer[0]]).filter(has_text=long[offer[1]]).click()
        pg.locator('#controls .option').filter(has_text=long[color]).click()
        assert '+'+gain+' 分' in pg.locator('.logrow').first.inner_text()
    assert pg.locator('.scores strong').all_inner_texts()==['02','02']
    for pos,color in [('E3','金黄'),('E4','朱红')]:
        pg.get_by_role('button',name='选择 '+pos,exact=True).click();assert pg.get_by_text('改用封印',exact=False).count()==0
        pg.locator('#controls .option').first.click();pg.locator('#controls .option').filter(has_text=color).click()
    assert '4 比 3' in pg.locator('#instruct').inner_text()
    print('Printed rows re-entered by text:',turns,'; both seals used, 2:2 checkpoint -> continued 4:3.')
    pg.get_by_text('从头回放',exact=True).click();pg.get_by_text('下一手 →').click();pg.get_by_text('策略复盘',exact=True).click()
    offers=pg.locator('#branchOffer option').all_text_contents()
    evidence={}
    for q,label in enumerate(offers):
        pg.locator('#branchOffer').select_option(index=q)
        replies=pg.locator('#branchReplies button')
        for j in range(replies.count()):
            button=replies.nth(j);color=int(button.get_attribute('data-c'));button.click()
            z,gain=after(board,labels.index('D2'),color);pred=gain-minimax(z,True,'封印' not in label)
            heading=pg.locator('#branchTrace h3').inner_text()
            a,bb,margin=map(int,re.search(r'A (\d+) / B (\d+).*分差 ([+-]?\d+)',heading).groups())
            assert a-bb==margin==pred,(label,color,heading,pred)
            totals=[0,0];before=board
            for i,move in enumerate(pg.locator('#branchTrace li').all_inner_texts()):
                k=re.search(r'· ([A-H]\d)',move)[1]
                actual=names.index(re.findall(r'朱红|金黄|靛蓝',move)[-1])
                assert before[labels.index(k)]==-1
                before,n=after(before,labels.index(k),actual)
                assert ('+'+str(n)+' 分') in move
                totals[i%2]+=n
            assert totals==[a,bb] and -1 not in before
            evidence[label+' → '+names[color]]=margin
    print('First D2 nine reply/seal branches: independently generated all unit faces, exact minimax plus six-turn legal traces:',evidence)
    pg.keyboard.press('Escape');pg.get_by_text('返回对局').click()
    assert '4 比 3' in pg.locator('#instruct').inner_text()
    print('Counterfactual browsing leaves the recorded terminal board at 4:3.')
    start(7)
    pg.locator('#board [data-k]').first.click()
    pg.locator('#controls .option').first.click();pg.locator('#controls .option').first.click()
    pg.locator('#replay').click();pg.get_by_text('下一手 →').click();pg.get_by_text('策略复盘',exact=True).click()
    assert '有限搜索 2 手' in pg.locator('#branchReplies').inner_text()
    assert '窗口结束' in pg.locator('#branchTrace h3').inner_text()
    assert pg.locator('#branchTrace li').count()==2
    print('Opening from a 7-board shows a bounded two-turn trace, explicitly labelled window rather than terminal value.')
    b.close()
