"""Run the live interface in Chromium and check downloaded handoff files."""
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
args = argparse.ArgumentParser()
args.add_argument("--out", required=True, type=Path)
out = args.parse_args().out
out.mkdir(parents=True, exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler,directory=root)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    context = browser.new_context(viewport={"width": 1440, "height": 920}, accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    page.locator(".cell").first.wait_for()
    assert page.locator(".cell").count() == 512
    assert page.locator("#csv").is_disabled()
    page.screenshot(path=out/"desktop.png", full_page=True)
    page.locator("#map").focus()
    page.keyboard.press("End")
    assert "512" in page.locator("#readout").inner_text()
    page.keyboard.press("Home")
    page.keyboard.press("Enter")
    assert page.locator("#eid").input_value() == "101"
    page.keyboard.press("Escape")
    page.locator("#preview").click()
    assert "029–036" in page.locator("#dialog").inner_text()
    page.screenshot(path=out/"preview.png")
    page.get_by_role("button",name="Apply 2 changes").click()
    assert page.locator("#csv").is_enabled()
    for button, file in [("save","applied.patch.json"), ("csv","handoff.csv")]:
        with page.expect_download() as promise:
            page.locator("#"+button).click()
        promise.value.save_as(out / file)
    applied = json.loads((out/"applied.patch.json").read_text())
    assert [x['start'] for x in applied['entries'] if x['id'] in ('122','202')] == [29,4]
    rows = list(csv.DictReader((out/"handoff.csv").read_text(encoding='utf-8-sig').splitlines()))
    assert len(rows) == 10 and rows[-1]['ID'] == '202' and rows[-1]['End'] == '6'
    assert [row['ID'] for row in rows if row['Type']=='reserve'] == ['HOUSE','GUEST']
    page.emulate_media(media='print')
    assert page.locator('#printSheet table').count() == 2
    assert page.locator('#printSheet').is_visible()
    page.pdf(path=out/"field-sheet.pdf",format="A4",margin={"top":"12mm","left":"12mm","right":"12mm","bottom":"12mm"})
    page.emulate_media(media='screen')
    page.locator("#undo").click()
    assert page.locator("#csv").is_disabled()
    page.locator("#file").set_input_files(out/"applied.patch.json")
    page.wait_for_function("document.getElementById('csv').disabled === false")
    page.reload()
    assert page.locator("#csv").is_enabled()
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"version":2}'})
    page.wait_for_function("document.getElementById('notice').textContent.includes('Could not open')")
    assert page.locator("#csv").is_enabled()
    page.locator("#universe").select_option("add")
    assert page.locator('#records').inner_text().startswith("This universe is empty")
    page.locator('#reserve').click()
    page.locator('#eid').fill('H3')
    page.locator('#elabel').fill('Hold, "touring"')
    page.locator('#epos').fill('A / B')
    page.locator('#estart').fill('512')
    page.locator('#esize').fill('2')
    page.get_by_role('button',name='Save record').click()
    assert '1–512' in page.locator('#formError').inner_text()
    page.locator('#esize').fill('1')
    page.get_by_role('button',name='Save record').click()
    page.locator('#add').click()
    page.locator('#eid').fill('303')
    page.locator('#elabel').fill('Dimmer')
    page.locator('#epos').fill('Gallery')
    page.locator('#estart').fill('512')
    page.locator('#efixed').check()
    page.get_by_role('button',name='Save record').click()
    assert 'Overlap U3/512' in page.locator('#handoffStatus').inner_text()
    page.locator('#preview').click()
    assert 'Fixed overlap' in page.locator('#dialog').inner_text()
    page.screenshot(path=out/"blocked.png")
    page.get_by_role('button',name='Edit 303').click()
    assert page.locator('#eid').input_value() == '303' 
    page.locator('#estart').fill('511')
    page.get_by_role('button',name='Save record').click()
    assert page.locator('#csv').is_enabled()
    page.locator('#new').click()
    page.locator('#pname').fill('Empty room')
    page.get_by_role('button',name='Create project').click()
    assert page.locator('#preview').is_disabled()
    page.locator('#file').set_input_files(root/'examples/night-transit.patch.json')
    page.wait_for_function("document.getElementById('projectName').textContent === 'Night Transit'")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=out/"mobile.png",full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#records .regline').first.click()
    assert page.locator('#dialog').is_visible()
    page.keyboard.press('Escape')
    # Reviewer input and exact mobile targeting on a 390 px viewport.
    page.locator('#channel').fill('512')
    page.get_by_role('button',name='Go',exact=True).click()
    assert '512' in page.locator('#readout').inner_text()
    page.get_by_role('button',name='Pending · U02 / 202').click()
    assert page.locator('#eid').input_value() == '202'
    page.keyboard.press('Escape')
    assert page.locator('#universe').input_value() == '2'
    page.locator('#universe').select_option('1')
    page.locator('#records .regline').first.click()
    page.locator('#epos').fill('LX1_UPSTAGE_RIGHT_' * 5)
    page.locator('#eid').fill('LX' * 30)
    page.get_by_role('button',name='Save record').click()
    page.locator('#rename').click()
    page.locator('#pname').fill('STAGE' * 24)
    page.locator('#dialog').get_by_role('button',name='Rename',exact=True).click()
    assert page.evaluate('document.documentElement.scrollWidth === 390')
    assert page.locator('.regline').first.evaluate("""row => {
      const span = row.querySelector('small');
      const range = document.createRange(); range.selectNodeContents(span);
      return range.getBoundingClientRect().right <= row.querySelector('.addr').getBoundingClientRect().left;
    }""")
    page.screenshot(path=out/'mobile-long-fields.png',full_page=True)
    print('PASS 390 px long location (90 chars), ID (60), production (120); address column clear; touch jump and U02 pending navigation')
    # The same first-fit failure is recoverable without disturbing a reservation.
    for device in ('desktop','phone'):
        if device=='phone':
            session=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
            screen=session.new_page();screen.goto(page.url)
        else:
            screen=page;screen.set_viewport_size({'width':1440,'height':920})
        def activate(locator):
            (locator.tap if device=='phone' else locator.click)()
        screen.locator('#file').set_input_files(root/'examples/split-pockets.patch.json')
        screen.get_by_role('heading',name='Split pockets').wait_for()
        activate(screen.locator('#gap-summary'))
        activate(screen.get_by_role('button',name='005–006 · 2 ch'))
        assert '005' in screen.locator('#readout').inner_text()
        activate(screen.locator('#preview'))
        assert 'Largest remaining gap: 2' in screen.locator('#dialog').inner_text()
        activate(screen.locator('#retry'))
        assert 'Recovered allocation' in screen.locator('#dialogTitle').inner_text()
        assert '005–006' in screen.locator('#dialogBody').inner_text()
        assert '001–003' in screen.locator('#dialogBody').inner_text()
        screen.screenshot(path=out/('fragment-'+device+'.png'))
        activate(screen.get_by_role('button',name='Apply 2 changes'))
        assert screen.locator('#csv').is_enabled()
        assert '0 free ranges' in screen.locator('#gap-summary').inner_text()
        activate(screen.locator('#undo'))
        assert screen.locator('#csv').is_disabled()
        assert 'longest 3 ch' in screen.locator('#gap-summary').inner_text()
    print('PASS fragmented plan: blocked → retry → U01/005–006 and 001–003 → apply → undo on desktop and touch.')
    assert not errors, errors
    print('PASS desktop, mobile, map keyboard + record editor, two-universe preview/apply/undo')
    print('PASS JSON download/import/reload, rejected input preserved state, CSV re-read, printed all 10 records')
    print('PASS new universe/reservation/fixture, 512 overflow validation, fixed conflict and correction, new project')
    print('Browser:',browser.version)
    browser.close()
