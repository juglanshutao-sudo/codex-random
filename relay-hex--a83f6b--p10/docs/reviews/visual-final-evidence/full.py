from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import json,sys
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory='/tmp/a83f-visual-final'))
Thread(target=s.serve_forever,daemon=True).start()
def run(app,width,height,touch):
  context=b.new_context(viewport={'width':width,'height':height},has_touch=touch,is_mobile=touch,device_scale_factor=1)
  page=context.new_page()
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{s.server_port}/{app}/')
  page.set_default_timeout(2500)
  loc=page.locator
  def press(x):
    l=loc(x); l.tap() if touch else l.click()
  def st(x): return loc(x).inner_text()
  overflow=page.evaluate('document.documentElement.scrollWidth-innerWidth')
  if 'cord' in app:
    number=1 if touch else 0
    loc('#shift').select_option(str(number))
    pairs=[];cues=[];beats={};budget=80
    while st('#cue')!='Shift complete' and budget:
      budget-=1
      pairLabels=loc('.cord small').all_text_contents(); pairs.append(pairLabels);cues.append(st('#cue'))
      if st('#beat')=='06': page.screenshot(path='/tmp/a83f-visual-final/cord-'+str(width)+'.png',full_page=True)
      jackNames=loc('.jack .jack-name').all_text_contents()
      jstates=[x.split(' ·')[0] for x in loc('.jack-state').all_text_contents()]
      def inspect_pair(i): press(f'[data-pair="{i}"]')
      for wanted in ['Clear cord','Patched','On hold']:
        handled=False
        for i,l in enumerate(pairLabels):
          if wanted!=l: continue
          inspect_pair(i)
          if wanted=='On hold':
            text=st('#cue')
            who=next((n for n in jackNames if n in text),None)
            if who and jstates[jackNames.index(who)]=='Idle':
              press(f'[data-port="{jackNames.index(who)}"]');handled=True
            else: continue
          else: press('#compactAction' if touch else '#primary');handled=True
          break
        if handled: break
      else:
        if 'Available' in pairLabels and 'Calling' in jstates: press(f'[data-port="{jstates.index("Calling")}"]')
        else:
          if st('#primary')!='Wait one beat':
            break
          press('#primary')
      beats[st('#beat')]=st('#score')
      if st('#beat')=='05': page.reload()
    terminal=[st('#beat'),st('#score'),st('#misses'),st('#cue')];assert terminal[3]=='Shift complete',(terminal,st('#detail'))
    assert terminal[1] in ['3/3','6/6'],terminal
    assert any(all(p!='Available' for p in pair) for pair in pairs)
    press('#history');loc('#scrub').fill('1')
    review=[st('#playStatus'),st('#playAction'),st('#playPairs')];assert 'Beat 01' in review[0]
    press('#close');press('#restart');press('#close');assert st('#score')==terminal[1]
    press('#restart');press('#confirm');assert st('#beat')=='00'
    loc('#shift').select_option(str(1-number));press('#primary');loc('#shift').select_option(str(number))
    assert st('#beat')=='00'
    print(json.dumps({'app':app,'width':width,'terminal':terminal,'review':review,'overflow':overflow,'pageerrors':errors,'restart':'cancel and confirm passed','sawBothPairs':True}),flush=True)
  else:
    press('#new');loc('input[value=local]').check();press('button[value=begin]')
    # Build two independent games, using a different horizontal or vertical track from the bundled example.
    if touch:
      moves=[0,21,1,22,2,23,3,24,4,25,5,26,6,27]
      expected='Mint wins.'
    else:
      moves=[1,2,8,3,15,4,22,5,29,6,36,12,43]
      expected='Copper wins.'
    for n in moves: press(f'[data-i="{n}"]')
    assert st('#status')==expected,(st('#status'),st('#instruction'))
    game=[st('#status'),st('#instruction'),st('#at')]
    assert loc('.win-trace circle').count()==7
    page.screenshot(path='/tmp/a83f-visual-final/hex-'+str(width)+'.png',full_page=True)
    press('#prev');assert st('#phase')=='Replay' and loc('.win-trace').count()==0
    loc('#scrub').fill('0');assert 'opening board' in st('#instruction')
    # The opening frame forbids moves. Native Playwright honors aria-disabled; force pointer for a real pressure event.
    cell=loc('[data-i="34"]');box=cell.bounding_box()
    if touch: page.touchscreen.tap(box['x']+box['width']/2,box['y']+box['height']/2)
    else: page.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
    assert st('#at').startswith('0 /')
    press('#live');assert st('#status')==expected
    page.reload();assert st('#status')==expected
    rec=loc('#moves button').nth(2);rec.focus();page.keyboard.press('Enter')
    active=page.evaluate('document.activeElement.tagName + ":" + document.activeElement.id');scroll=loc('#moves').evaluate('l=>l.scrollTop')
    assert rec.evaluate('el=>el===document.activeElement');page.keyboard.press('Tab');assert loc('#moves button').nth(3).evaluate('el=>el===document.activeElement')
    press('#live');press('#new');press('#new-dialog button[value=cancel]');assert st('#status')==expected
    press('#new');loc('input[value=solo-second]').check();press('button[value=begin]')
    loc('#swap').wait_for(state='visible');press('#swap')
    page.wait_for_function('document.querySelector("#at").textContent==="3 / 3"')
    assert st('#seat1')=='You'
    print(json.dumps({'app':app,'width':width,'terminal':game,'overflow':overflow,'pageerrors':errors,'restart':'cancel, confirm and swap passed','activeAfterRecordEnter':active,'scrollAfter':scroll}),flush=True)
  assert not errors
  context.close()
with sync_playwright() as w:
  b=w.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for app in ['relay-hex--a83f6b--p10','cord-exchange--a83f6b--p09']:
    if len(sys.argv)>1 and sys.argv[1] not in app: continue
    for dims in [(1280,850,False),(390,844,True)]: run(app,*dims)
  b.close()
s.shutdown()
