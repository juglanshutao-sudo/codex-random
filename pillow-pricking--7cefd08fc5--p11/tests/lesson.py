"""Independently check the gesture reader, edited offline lesson and print output."""
import argparse, functools, http.server, json, shutil, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--out",required=True,type=Path)
out=parser.parse_args().out.resolve()
out.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=BASE))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as runtime, tempfile.TemporaryDirectory() as td:
    browser=runtime.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1350,'height':900},reduced_motion="reduce")
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url)
    p.select_option('#thread','Copper')
    p.click('#handMode')
    assert p.locator('#prev').is_disabled()
    assert p.locator('#afterLanes span').all_text_contents()==['Copper','Flax','Indigo','Sage']
    orders=[['Copper','Indigo','Flax','Sage'],['Indigo','Copper','Sage','Flax'],['Indigo','Sage','Copper','Flax']]
    relations=['Flax over Indigo','Indigo over Copper · Sage over Flax','Copper over Sage']
    for i in range(3):
        p.click('#next')
        assert p.locator('#relation').inner_text()==relations[i]
        assert p.locator('#afterLanes span').all_text_contents()==orders[i]
        if i==1:
            p.screenshot(path=out/'desktop.png')
            p.set_viewport_size({'width':390,'height':844})
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            p.screenshot(path=out/'narrow.png')
            p.set_viewport_size({'width':1350,'height':900})
    p.click('#next')
    assert p.inner_text('#progress')=='Move 0 of 2 · Stitch 2'
    p.click('#prev')
    assert p.inner_text('#progress')=='Move 3 of 3 · Stitch 1'
    p.click('#restart')
    assert p.inner_text('#progress')=='Move 0 of 3 · Stitch 1'
    seen=[p.inner_text('#progress')]
    while not p.locator('#next').is_disabled():
        p.click('#next')
        seen.append(p.inner_text('#progress'))
        assert len(seen)<=33
    assert len(set(seen))==33 and seen[-1]=='Move 3 of 3 · Stitch 9'
    while not p.locator('#prev').is_disabled():
        assert p.inner_text('#progress')==seen.pop()
        p.click('#prev')
    assert seen==['Move 0 of 3 · Stitch 1']
    # Recompute the lesson after a genuine working-stitch edit.
    p.click('#sites [data-index="1"]')
    p.select_option('#word','CTC')
    p.locator('#edit button').click()
    assert p.inner_text('#progress')=='Move 0 of 3 · Stitch 2'
    with p.expect_download() as dl:p.click('#lesson')
    saved=Path(td)/'edited.html';dl.value.save_as(saved)
    ctx=browser.new_context(offline=True)
    hand=ctx.new_page();hand.set_content(saved.read_text())
    assert hand.locator('section').count()==9 and hand.locator('ol li').count()==25
    changed=hand.locator('[data-site="S2"]')
    assert 'S2.R with Flax' in changed.inner_text() and changed.locator('li').count()==3
    assert hand.locator('script,link,img').count()==0
    hand.set_content((BASE/'examples/copper-lesson.html').read_text())
    assert hand.locator('ol li').count()==24
    assert 'S2.L with Ochre' in hand.locator('[data-site="S2"]').inner_text()
    hand.pdf(path=out/'copper-lesson.pdf',format='A4')
    assert not errors
    browser.close()
server.shutdown()
print("PASS 33 ordered replay states forward/backward, 3 hand-calculated intermediate permutations and their overpasses, restart, 24 original / 25 edited offline gestures, changed partner, portable printing and 390px layout.")
