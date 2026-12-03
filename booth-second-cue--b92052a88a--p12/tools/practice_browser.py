"""Exercise public rehearsal controls, staged reports and downloaded records."""
import argparse, functools, http.server, json, pathlib, shutil, threading
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--capture',type=pathlib.Path);args=parser.parse_args()
if args.capture:args.capture.mkdir(exist_ok=True,parents=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
def check(page,small=False):
    page.goto(url);page.wait_for_load_state('networkidle')
    errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
    page.locator('#manual summary').click()
    def file(rec):
        page.locator('#load').set_input_files(dict(name='show.json',mimeType='application/json',buffer=json.dumps(rec).encode()))
        page.wait_for_function('!document.querySelector("#result").hidden')
        page.wait_for_timeout(60)
    def take(name,selector=None):
        if not args.capture:return
        if selector:page.locator(selector).screenshot(path=args.capture/(name+'.png'))
        else:page.screenshot(path=args.capture/(name+'.png'),full_page=True)
    rec=json.loads((root/'examples/ferry-perfect.json').read_text());offsets=[]
    for n in (0,1,2):
        data=json.loads(json.dumps(rec))
        for a in data['actions']:
            if a['kind']!='leader':a['tick']+=n
        file(data)
        first=page.locator('.join-card').first
        assert f'{n} tail blank' in first.inner_text() and 'First F 0' in first.inner_text()
        offsets.append([100-n,first.locator('.join-sides').inner_text()])
    if not small:take('report-desktop','#result')
    first.locator('.rehearse').click();page.locator('#pMotor').fill('80');page.locator('#pThrow').fill('6')
    page.locator('#trialForm button').click();assert '98 → 100' in page.locator('#trialFeedback').inner_text()
    assert 'tick 380' in page.locator('.join-card').nth(1).inner_text()
    if small:
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        take('practice-narrow');take('narrow-control','#practice')
    else:take('practice-desktop','#result')
    page.locator('#audition').click();page.wait_for_timeout(180)
    page.wait_for_function('document.querySelector("#watch").textContent==="Pause strip"')
    assert page.locator('#sound').get_attribute('aria-pressed')=='true'
    page.locator('#watch').click()
    page.locator('#pMotor').fill('0');assert not page.locator('#keepTrial').is_visible()
    page.locator('#trialForm button').click();assert 'Trial unavailable' in page.locator('#trialFeedback').inner_text()
    page.locator('#pMotor').fill('80');page.locator('#trialForm button').click();page.locator('#closePractice').click()
    assert '98/100' in page.locator('#marks').inner_text()
    page.locator('.rehearse').first.click();page.locator('#pMotor').fill('80');page.locator('#pThrow').fill('6')
    page.locator('#trialForm button').click();page.locator('#keepTrial').click()
    assert '100/100' in page.locator('#marks').inner_text()
    with page.expect_download() as capture:page.locator('#export').click()
    output=json.loads(pathlib.Path(capture.value.path()).read_text())
    assert output==json.loads((root/'examples/ferry-rehearsed.json').read_text())
    page.reload();page.locator('#manual summary').click();page.locator('#restore').click()
    assert '100/100' in page.locator('#marks').inner_text()
    for film,lengths,gaps,pick,throw in [('mail',(182,204),(74,88),(24,12),7),('glass',(208,185),(90,78),(12,28),5)]:
        acts=[];start=0
        for r in (0,1):
            end=start+lengths[r]
            acts.extend([dict(tick=start+(1 if r else 0),kind='leader',value=gaps[r]-pick[r]//2),
                         dict(tick=end-gaps[r],kind='motor'),dict(tick=end-throw+(4 if r else 0),kind='throw')])
            start=end
        file(dict(format='second-cue/1',film=film,actions=acts))
        page.locator('.rehearse').nth(1).click();page.locator('#pThrow').fill(str(throw))
        page.locator('#trialForm button').click();assert '100/100' in page.locator('#marks').inner_text()
        page.locator('#keepTrial').click()
    file(dict(format='second-cue/1',film='ferry',actions=[]))
    assert 'safety throw' in page.locator('.join-card').first.inner_text()
    page.locator('.rehearse').first.click();page.locator('#trialForm button').click()
    assert 'safety throw' not in page.locator('.join-card').first.inner_text()
    assert 'safety throw' in page.locator('.join-card').nth(1).inner_text()
    assert not errors,errors
    return {'viewport':page.viewport_size,'offsetDiagnostics':offsets,'savedFullTrace':output,'otherFilms':['mail','glass'],'audition':True,'invalidRollback':True,'safetyIsolated':True,'pageErrors':errors}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    result=[]
    for size in [(1280,850),(390,844)]:
        page=b.new_page(viewport=dict(width=size[0],height=size[1]),has_touch=size[0]<500,is_mobile=size[0]<500)
        result.append(check(page,size[0]<500));page.close()
    print(json.dumps(result,indent=2));b.close()
server.shutdown()
