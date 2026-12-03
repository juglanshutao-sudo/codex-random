"""Real Chromium UI using a loopback static server. No production answer is read."""
from pathlib import Path
import json, itertools, os, tempfile
from playwright.sync_api import sync_playwright

project=Path(__file__).resolve().parents[1]
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(project)))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
ev=project/'evidence'
def decode(page):
    lines=[s.split('、') for s in page.locator('.tile span').all_text_contents()]
    words=sorted(set().union(*lines))
    pairs=[(a,b,len(set(lines[a])&set(lines[b]))) for a,b in itertools.combinations(range(len(lines)),2)]
    moves=[]
    for i,row in enumerate(lines):
        for out in row:
            for into in set(words)-set(row):
                trial=[set(r) for r in lines];trial[i].remove(out);trial[i].add(into)
                if all(len(trial[a]&trial[b])==1 for a,b,_ in pairs):moves.append((i,out,into))
    assert len(moves)==1
    return pairs,moves[0]
def choose(page, id, index):
    c=page.locator('#'+id);c.focus();c.press('Alt+ArrowDown');page.keyboard.press('Home')
    for _ in range(index):page.keyboard.press('ArrowDown')
    page.keyboard.press('Enter')
def pick_pair(page,a,b):
    choose(page,'left',a);choose(page,'right',b)
    assert int(page.locator('#left').input_value())==a and int(page.locator('#right').input_value())==b
def press(page,id):
    node=page.locator('#'+id);node.focus();node.press('Enter')
def named_choice(page,id,txt):
    opts=page.locator('#'+id+' option').all_text_contents()
    choose(page,id,opts.index(txt))
with tempfile.TemporaryDirectory(prefix='imprint-browser-') as scratch, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--disable-dev-shm-usage'],env={**os.environ,'XDG_CONFIG_HOME':scratch+'/config','XDG_CACHE_HOME':scratch+'/cache'})
    page=browser.new_page(viewport={'width':1280,'height':850},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda err: errors.append(str(err)))
    page.goto(url);page.screenshot(path=ev/'desktop.png')
    verified=[]
    for level in range(3):
        pairs,(card,out,into)=decode(page)
        initial_disabled=page.locator('#repair-open').is_disabled()
        assert initial_disabled
        needed=([next(x for x in pairs if x[2]!=1)] if level==0 else
                [x for x in pairs if x[2]!=1][:2] if level==1 else
                [next(x for x in pairs if x[2]==k) for k in [0,2]])
        for a,b,n in needed:
            pick_pair(page,a,b);press(page,'record')
        if level==0:
            before=page.locator('#notes').inner_text()
            page.reload();assert page.locator('#notes').inner_text()==before
        press(page,'repair-open')
        choose(page,'rcard',card)
        named_choice(page,'out',out)
        if level==0:
            wrong=next(s for s in page.locator('#into option').all_text_contents() if s!=into)
            named_choice(page,'into',wrong);page.locator('#repairform button').press('Enter')
            assert '原牌组已保留' in page.locator('#verdict').inner_text()
            assert decode(page)[1]==(card,out,into)
        named_choice(page,'into',into)
        page.locator('#repairform button').press('Enter')
        assert '全部 '+str(len(pairs))+' 组牌对' in page.locator('#finish').inner_text()
        verified.append(dict(level=level+1,card=card+1,remove=out,insert=into,verifiedPairs=len(pairs)))
        if level==2:
            page.screenshot(path=ev/'restored.png',full_page=True)
            with page.expect_download() as dl:press(page,'report')
            dl.value.save_as(ev/'sample-report.json')
            report=json.loads((ev/'sample-report.json').read_text())
            assert all(len(p['marks'])==1 for p in report['verifiedPairs'])
            page.reload();assert page.locator('#finish').is_visible()
            press(page,'replay');assert page.locator('#finish').is_hidden() and decode(page)[1]==(card,out,into)
        else:press(page,'next')
    mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
    mobile.goto(url);mobile.screenshot(path=ev/'small.png')
    mobile.locator('#record').tap();assert mobile.locator('#notes .note').count()==1
    mobile.locator('.tile').nth(3).tap();assert mobile.locator('#right').input_value()=='3'
    mobile.locator('#repair-open').tap();assert mobile.locator('#repair').is_visible()
    mobile.locator('#seedbox summary').tap();mobile.locator('#seed').fill('海边校版')
    mobile.locator('#seedform button').first.tap();assert mobile.locator('#repair').is_hidden()
    seed_input=mobile.locator('#seed')
    mobile.locator('#seedbox summary').tap();seed_input.fill('   ')
    mobile.locator('#seedform button').first.tap();assert not seed_input.evaluate('e=>e.validity.valid')
    mobile.locator('#random').tap();assert seed_input.input_value().startswith('印-')
    for w in [320,390,768,1280]:
        mobile.set_viewport_size({'width':w,'height':844})
        assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors
    print(json.dumps(dict(browser=browser.version,keyboardProgression=verified,persistence=True,invalidAttemptPreserved=True,reportDecoded=True,replay=True,touchActions=6,reducedMotion=True,widthsWithoutOverflow=[320,390,768,1280],pageErrors=errors),ensure_ascii=False,indent=2))
    browser.close()
