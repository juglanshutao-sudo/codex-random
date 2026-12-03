"""V1 product review. Drive visible controls; read public evidence and playback."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT=Path('/tmp/product15-v1')
HERE=Path(__file__).resolve().parent
project=sys.argv[1]
folder=next(ROOT.glob('induction-line*' if project=='p12' else 'crossing-stakes*'))
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(folder)))
Thread(target=server.serve_forever,daemon=True).start()

def play_cards(p):
    labels=['日轮','弯月','辰星']
    def card(text):
        sig,n=text.split()
        return labels.index(sig)*3+int(n)-1
    def predicts(rule, a, b):
        ds=(b//3-a//3)%3
        dn=(b%3-a%3)%3
        return [ds==0,ds!=0,dn==0,dn!=0,ds==1,ds==2,dn==1,dn==2,(ds==0)!=(dn==0),ds!=0 and dn!=0][rule]
    def seed(n):
        p.click('#new');p.fill('#seed',str(n));p.locator('#deal button').last.click()
    def candidates():
        p.click('#ledger')
        labels=p.locator('#modal details summary').all_text_contents()
        p.click('#close')
        return [i for i,label in enumerate(labels) if '与记录相容' in label]
    def claim(id_):
        p.select_option('#rule',str(id_));p.click('#claim');p.click('#confirm')
    def line(): return p.locator('#rail .cardname').all_text_contents()
    seed(730412)
    actions=0
    while len(pool:=candidates())>1:
        a=card(line()[-1])
        b=min(range(9),key=lambda b:abs(2*sum(predicts(r,a,b) for r in pool)-len(pool)))
        before=line()
        p.locator(f'[data-card="{b}"]').click()
        message=p.locator('#message').inner_text()
        after=line()
        assert (len(after)==len(before)+1) if '通过' in message else (after==before)
        actions+=1
        print('Public candidates',pool,'last',before[-1],'trial',b,'→',message,'line',after,flush=True)
    print('Evidence uniquely identifies',p.locator('#rule option').nth(pool[0]).inner_text())
    claim(pool[0]);assert '规则已破译' in p.locator('#modal').inner_text()
    p.click('#read')
    for i in range(actions+1):
        assert f'步骤 {i} /' in p.locator('#modal').inner_text()
        p.click('#next')
    assert p.locator('#next').is_disabled()
    p.click('#close');p.reload()
    assert '已破译' in p.locator('#message').inner_text()
    assert p.locator('.handcard:disabled').count()==9
    print('Win, step replay and persisted terminal state verified.')
    seed(730412)
    # Deliberately use the first refuted hypothesis twice, as a player can.
    bad=next(i for i in range(10) if i not in candidates())
    before=line()
    claim(bad)
    print('Wrong claim:',p.locator('#modal').inner_text())
    assert '裁判给出了反例' in p.locator('#modal').inner_text()
    p.click('#revise')
    assert line()==before
    claim(bad)
    assert '裁定印已用尽' in p.locator('#modal').inner_text()
    print('Repeated a public, already disproved hypothesis twice; second submission spends the final seal.')
    print('Loss:',p.locator('#modal').inner_text())
    p.click('#read');p.click('#next');p.click('#next')
    assert p.locator('#next').is_disabled()
    p.click('#close');p.reload()
    assert '封印耗尽' in p.locator('#message').inner_text()
    seed(417)
    contexts=[]
    for trial in [1,2,1]:
        prefix=line()
        p.locator(f'[data-card="{trial}"]').click()
        after=line()
        contexts.append((prefix[-1],trial,p.locator('#message').inner_text(),after[-1]))
    print('Same card following different real predecessors:',contexts)
    assert '拒绝' in contexts[0][2] and contexts[0][0]==contexts[0][3]
    assert '通过' in contexts[1][2] and '通过' in contexts[2][2] and contexts[2][0]!=contexts[0][0]
    assert p.locator('#rail .reject').filter(has_text='日轮 2').count()==1
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')

def play_dice(p):
    def press(c):
        button=p.locator(f'[data-c="{c}"]')
        assert button.is_enabled(),c
        button.click()
    def start(s):
        p.click('#resetBtn');p.fill('#seedIn',s);p.click('#seedGo')
    def positions():
        return [x.split('/')[0].split()[-1] for x in p.locator('.team').all_inner_texts()]
    def review():
        p.click('#reviewBtn')
        info=p.locator('#dialogBody').inner_text()
        p.click('#closeDialog')
        return info
    # Same dice and state, two different A +2 choices, replay should identify one.
    replays=[]
    for c in ['pick:0','pick:2']:
        start('024')
        label=p.locator(f'[data-c="{c}"]').inner_text().replace('\n',' ')
        press(c)
        f=review()
        print('Selected',label,'=> replay:',repr(f))
        replays.append(f)
    assert replays[0]==replays[1]
    # Independent blind loss policy: always camp and favor the first allowed action.
    start('mountain-review')
    counter=0
    while p.locator('#sameAgain').count()==0:
        if p.locator('[data-c^="pick:"]:enabled').count():
            p.locator('[data-c^="pick:"]:enabled').first.click()
        elif p.locator('[data-c^="anchor:"]').count():
            p.locator('[data-c^="anchor:"]').last.click()
        elif p.locator('[data-c="bank"]').count():press('bank')
        else: press('next')
        counter+=1
        assert counter<50
    print('Unseen seed, always camp:',p.locator('#play h3').inner_text(),positions(),counter)
    assert '未能会师' in p.locator('#play h3').inner_text()
    for name in ['cascade','cascade-prevented','win']:
        fx=json.loads((folder/'examples'/f'{name}.json').read_text())
        start('024')
        for i,c in enumerate(fx['commands']):
            # Compare visible truncated movement with the button's accessible label, including cap at summit.
            for opt in p.locator('button.option:enabled').all():
                text=opt.inner_text().strip()
                aria=opt.get_attribute('aria-label')
                if '+1' in text and '前进2格' in aria:
                    print('Summit mismatch at command',i,repr(text),repr(aria))
            press(c)
        end=p.locator('#play .playBody').inner_text()
        print(name,end.replace('\n',' / '),positions())
        if name=='cascade':
            assert positions()==['0','2']
        elif name=='cascade-prevented':
            assert positions()==['2','3']
        else:
            assert positions()==['9','9'] and '胜利' in end
        extent=len(fx['commands'])
        p.click('#reviewBtn')
        assert f'步骤 {extent} / {extent}' in p.locator('.steps').inner_text()
        p.click('#prev');assert f'步骤 {extent-1} / {extent}' in p.locator('.steps').inner_text()
        p.click('#nextFrame');p.click('#closeDialog')
        p.reload();assert p.locator('#play .playBody').inner_text()==end
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('Replay backward/forward and reload verified on paired cascade and win.')

with sync_playwright() as framework:
    with framework.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) as browser:
        for w,h in [(1280,800),(375,812)]:
            ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500)
            page=ctx.new_page()
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            print('\nViewport',w,h,flush=True)
            (play_cards if project=='p12' else play_dice)(page)
            assert not errors,errors
            ctx.close()
print('All review assertions passed.')
