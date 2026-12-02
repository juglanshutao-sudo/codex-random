"""Download, open and read one resident's four-time print on desktop and mobile."""
import functools, hashlib, json, sys
from pathlib import Path
from http.server import ThreadingHTTPServer
from threading import Thread
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
from flow import ROOT, QuietHandler

out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence/v3';out.mkdir(exist_ok=True,parents=True)
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=ROOT));Thread(target=server.serve_forever,daemon=True).start()
report={};base=f'http://127.0.0.1:{server.server_port}';errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    d=browser.new_context(viewport={'width':1366,'height':920},accept_downloads=True);p=d.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(base);p.locator('[data-room="4-2-0"]').click()
    address=p.locator('#currentroom').inner_text();assert '修琴师' in address;stories=p.locator('.contact-sheet li>p').all_inner_texts();assert len(set(stories))==4
    for t in range(4):
        p.locator(f'[data-impression="{t}"]').click();assert p.locator(f'[data-time="{t}"]').get_attribute('aria-pressed')=='true';assert p.locator('#window-marker').get_attribute('data-selected')=='4-2-0'
    p.screenshot(path=out/'desktop-journal.png')
    with p.expect_download() as dl:p.locator('[data-action="journal"]').click()
    path=out/'household.svg';dl.value.save_as(path);root=ET.parse(path).getroot();ns={'s':'http://www.w3.org/2000/svg'};meta=json.loads(root.find('s:metadata',ns).text);assert meta['room']=='4-2-0' and meta['time']==3 and meta['kind']=='window-journal';assert len(root.findall('s:g[@data-impression]',ns))==4
    for text in stories:assert any(node.text==text for node in root.findall('.//s:text',ns))
    assert root.find('.//s:g[@data-location="4-2-0"]',ns) is not None
    p.locator('#close').click();p.locator('#export').click();p.locator('.frame-list input[value="1"]').check()
    with p.expect_download() as dl:p.locator('[data-action="download"]').click()
    street=out/'four-impressions.svg';dl.value.save_as(street);streetroot=ET.parse(street).getroot();panels=streetroot.findall('s:svg',ns);assert len(panels)==4 and all(x.attrib['viewBox']=='0 0 1240 440' for x in panels)
    p.locator('#close').click();p.screenshot(path=out/'desktop-street.png');p.close();d.close()
    ctx=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce',accept_downloads=True);q=ctx.new_page();q.on('pageerror',lambda e:errors.append(str(e)));q.goto(base);q.locator('#library').tap();q.locator('#file').set_input_files(path);q.wait_for_function('document.querySelector("dialog").dataset.mode==="story"');assert q.locator('#currentroom').inner_text()==address;assert q.locator('.contact-sheet li>p').all_inner_texts()==stories
    q.locator('[data-impression="0"]').tap();q.screenshot(path=out/'mobile-journal.png');q.locator('#close').tap();q.screenshot(path=out/'mobile-street.png');assert q.evaluate('document.documentElement.scrollWidth===innerWidth');q.locator('#read').tap();q.locator('[data-action="next"]').tap();assert q.locator('#currentroom').inner_text()!=address;q.locator('#close').tap();q.locator('#library').tap();q.locator('#file').set_input_files(ROOT/'evidence/edition.svg');q.wait_for_function('document.querySelector("h1").textContent.includes("潮汐")');q.locator('#export').tap();assert [int(x.input_value()) for x in q.locator('.frame-list :checked').all()]==[0,1,3];q.close();ctx.close()
    printed=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=out.resolve()));Thread(target=printed.serve_forever,daemon=True).start()
    print_page=browser.new_page(viewport={'width':1000,'height':960});print_page.goto(f'http://127.0.0.1:{printed.server_port}/household.svg');print_page.wait_for_selector('svg');print_page.evaluate('document.fonts.ready');print_page.screenshot(path=out/'household-print.png');print_page.close();printed.shutdown()
    browser.close()
server.shutdown();assert not errors,errors
print(json.dumps({'room':'4-2-0','address':address,'four_stories_exact_in_svg':True,'desktop_synced_four_times':True,'mobile_touch_reopened_and_changed_household':True,'mobile_opened_v1_street_edition':True,'household_bytes':path.stat().st_size,'household_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'four_street_panels':len(panels),'street_svg_bytes':street.stat().st_size,'page_errors':errors},ensure_ascii=False,indent=2))
