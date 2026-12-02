from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import json,sys
home=Path('/tmp/a83f-visual-final');ph='relay-hex--a83f6b--p10';pc='cord-exchange--a83f6b--p09'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(home)))
Thread(target=s.serve_forever,daemon=True).start()
def actual_path(stones):
    from collections import deque
    q=deque(i for i in stones if i<7); seen=set(q)
    while q:
        i=q.popleft()
        if i>=42:return True
        y,x=divmod(i,7)
        for dy,dx in [(0,1),(0,-1),(-1,0),(1,0),(-1,1),(1,-1)]:
            yy,xx=y+dy,x+dx
            j=yy*7+xx
            if 0<=xx<7 and 0<=yy<7 and j in stones and j not in seen:
                q.append(j);seen.add(j)
    return False
def tactics(page):
    game=home/ph/'evidence/fork-study.json'
    opening=json.loads(game.read_text())['moves']
    free=sorted(set(range(49))-set(opening)-{36})
    assert len(free)==20
    ans={}
    for reply in free:
        page.locator('#upload').set_input_files(game)
        page.wait_for_function('document.querySelector("#at").textContent==="29 / 29"')
        assert page.locator('[data-i="36"]').get_attribute('aria-label')=='B6, Copper'
        page.locator(f'[data-i="{reply}"]').tap()
        page.wait_for_function('document.querySelector("#status").textContent==="Copper wins."')
        row=page.locator('[aria-label^="Review turn 31"]').get_attribute('aria-label').split(', ')[1]
        target=(int(row[1])-1)*7+ord(row[0])-65
        assert target not in opening+[reply,36]
        assert actual_path(set(opening[::2])|{36,target})
        ans[reply]=target
        if reply==15:
            page.screenshot(path=str(home/'hex-fork-phone.png'),full_page=True)
    print('All 20 legal touch replies defeated; own BFS verified Copper connection. Replies:',ans,flush=True)
def dispatch(page,phone):
    paths=json.loads((home/pc/'evidence/v3-dispatch.json').read_text());entry='postOfficeFirst' if phone else 'stationFirst'
    route=paths[entry]['actions'];jack=[0,2,4,1];dest=[2,3,3,0]
    loc=page.locator;st=lambda x:loc(x).inner_text()
    def op(x):loc(x).tap() if phone else loc(x).click()
    loc('#shift').select_option('2')
    print(entry,'opening:',loc('.calling').all_text_contents(),flush=True)
    pair={};used=set()
    for count,a in enumerate(route,1):
        move=a['type']; c=a.get('call')
        if move=='answer':
            i=next(i for i,x in enumerate(loc('.cord small').all_text_contents()) if x=='Available');pair[c]=i;used.add(i)
            op(f'[data-port="{jack[c]}"]')
        elif move in ('patch','ring','clear'):
            op(f'[data-pair="{pair[c]}"]')
            if move=='patch':op(f'[data-port="{a["port"]}"]')
            else:op('#compactAction' if phone else '#primary')
        else:op(('#compactAction' if phone else '#primary') if st('#primary')=='Wait one beat' else '#defer')
        assert int(st('#beat'))==count,(entry,count,a,st('#detail'))
    assert st('#score')=='4/4' and st('#misses')=='0' and len(used)==2
    op('#history');loc('#scrub').fill('1'); details=[st(x) for x in ['#benchTotals','#playAction','#benchAction','#benchResult']]
    print(entry,details,flush=True)
    assert ('24 beats, 1 callback' if phone else '22 beats, 0 callbacks') in details[0]
    assert ('Post Office' if phone else 'Station') in details[1] and 'Station' in details[2]
    if phone:
        assert 'timeout at beat 3' in details[3]
        page.screenshot(path=str(home/'dispatch-phone.png'),full_page=False)
    op('#close');page.reload();assert st('#score')=='4/4'
with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for i,(app,phone) in enumerate([(pc,False),(pc,True),(ph,True)]):
    page=b.new_page(viewport={'width':390 if phone else 1280,'height':844 if phone else 850},has_touch=phone,is_mobile=phone)
    page.goto(f'http://127.0.0.1:{s.server_port}/{app}/')
    if app==pc: dispatch(page,phone)
    else:tactics(page)
    page.close()
  b.close()
s.shutdown()
