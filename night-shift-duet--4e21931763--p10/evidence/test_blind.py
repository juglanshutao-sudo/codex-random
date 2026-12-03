"""Exercise the standalone file, including its JSON download. No human listening."""
import json
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-crashpad-for-testing','--no-zygote','--single-process','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':860,'height':900})
    page.set_content((ROOT/'K17.html').read_text())
    page.wait_for_function("document.querySelector('audio').readyState >= 1")
    page.locator('audio').evaluate("(a)=>{a.currentTime=29.5;return a.play()}")
    page.wait_for_function("document.querySelector('audio').currentTime>30")
    page.locator('audio').evaluate("(a)=>a.pause()")
    page.click('#mark')
    page.locator('li input').fill('自动化字段往返样例')
    page.get_by_role('button',name='下载我的记录').click()
    assert not page.locator('form').evaluate('f=>f.checkValidity()')
    page.locator('#experience').fill('自动测试。没有进行人耳试听。')
    page.select_option('#device',label='没有听到输出')
    page.select_option('#prior',label='看过')
    with page.expect_download() as task:
        page.get_by_role('button',name='下载我的记录').click()
    out=Path(tmp)/'result.json'
    task.value.save_as(out)
    report=json.loads(out.read_text())
    assert 30<=report['marks'][0]['second']<31 and report['marks'][0]['note']=='自动化字段往返样例'
    assert report['played_intervals'] and report['description'].startswith('自动测试')
    page.get_by_role('button',name='移除此标记').click()
    assert page.locator('li').count()==0
    page.set_content((ROOT/'K17.html').read_text())
    page.evaluate('scrollTo(0,0)');page.screenshot(path=str(ROOT/'evidence/blind.png'),full_page=True)
    print(json.dumps(dict(source='K17.html as standalone document; no resource requests',browser=browser.version,
                         duration=page.locator('audio').evaluate('a=>a.duration'),
                         marked_at=report['marks'][0]['second'],download=task.value.suggested_filename,
                         validated_required_fields=True,removed_mark=True,kind='machine test only'),indent=2))
    browser.close()
