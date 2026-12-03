"""Cross-check all displayed branches against the independently scored puzzle oracle."""
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import subprocess
import sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence'/'v3'
out.mkdir(parents=True,exist_ok=True)
oracle = json.loads(subprocess.check_output(['node','tests/puzzles.cjs'],cwd=root))
server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
checked=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    for width,height in [(1280,800),(390,770)]:
        page=browser.new_page(viewport={'width':width,'height':height},has_touch=width==390,is_mobile=width==390,reduced_motion='reduce')
        errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        for i,puzzle in enumerate(oracle):
            page.locator('#mode').select_option('p'+str(i));page.locator('#start').click();page.locator('#hint').click();page.locator('#compare').click()
            assert page.locator('#studyChoice').evaluate('e=>e===document.activeElement')
            count=len(puzzle['candidates']);assert page.locator('#studyChoice option').count()==count
            assert page.locator('#studyChoice').input_value()==puzzle['optimal'][0]
            for candidate in puzzle['candidates']:
                edge,line=candidate['edge'],candidate['line'];page.locator('#studyChoice').select_option(edge)
                assert page.locator('#studyLine').inner_text()==' → '.join(line)
                label='当手闭合' if len(line)==1 else ('可保胜' if candidate['win'] else '最终落败')
                assert label in page.locator('#studyOutcome').inner_text()
                for j in range(len(line)):
                    button=page.locator('#studyNext')
                    if width==390:button.tap()
                    else:button.focus();page.keyboard.press('Enter')
                    assert page.locator('#studyStep').inner_text()==f'第 {j+1} / {len(line)} 手'
                explanation=page.locator('#studyExplain').inner_text()
                assert all(tri in explanation for tri in candidate['triangles'])
                if i==2 and edge=='AC':
                    page.screenshot(path=out/f'study-{width}.png');page.locator('#studyPrev').click();assert '第 4 / 5 手'==page.locator('#studyStep').inner_text()
                checked.append({'width':width,'puzzle':puzzle['name'],'edge':edge,'classification':label,'plies':len(line),'terminal':explanation})
            page.keyboard.press('Escape');assert not page.locator('#study').is_visible()
            assert page.locator('#occupied').inner_text()==str(len(puzzle['history'])) and page.locator('#moves button').count()==len(puzzle['history'])
            assert page.locator('#compare').evaluate('e=>e===document.activeElement')
        assert not errors;page.close()
    browser.close()
server.shutdown();print(json.dumps(checked,ensure_ascii=False,indent=2))
