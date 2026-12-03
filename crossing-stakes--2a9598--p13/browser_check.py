"""Drive production buttons using Desktop Chromium and a touch viewport."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parent
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:4443'
out=Path(sys.argv[2]) if len(sys.argv)>2 else BASE/'evidence'
out.mkdir(exist_ok=True,parents=True)
def load(name):return json.loads((BASE/'examples'/f'{name}.json').read_text())
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
    summaries=[]
    for mobile in (False,True):
        context=browser.new_context(viewport={'width':390 if mobile else 1440,'height':844 if mobile else 960},is_mobile=mobile,has_touch=mobile,device_scale_factor=1)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(url)
        def click(loc):loc.tap() if mobile else loc.click()
        def snap(name):page.screenshot(path=out/f'{name}.png',animations='disabled')
        def cmd(c):click(page.locator(f'[data-c="{c}"]'))
        def restart():
            click(page.locator('#resetBtn'));click(page.locator('#seedGo'))
        def check_end(fix):
            goal=fix['steps'][-1]
            assert page.locator('#progress').inner_text().count('/ 9')==2
            got=page.evaluate("JSON.parse(localStorage.getItem('crossing-stakes.v1')).commands")
            assert got==fix['commands']
            for i,line in enumerate(page.locator('.team').all_inner_texts()):assert f"{goal['pos'][i]} / 9" in line
        snap('mobile-open' if mobile else 'desktop-open')
        fixture=load('cascade' if mobile else 'win')
        for i,c in enumerate(fixture['commands']):
            cmd(c)
            if i==1 and not mobile:snap('desktop-play')
            if fixture['steps'][i+1]['phase']=='gate' and mobile and not (out/'mobile-gate.png').exists():
                page.evaluate('window.scrollTo(0,0)');snap('mobile-gate')
        check_end(fixture)
        page.evaluate('window.scrollTo(0,0)')
        snap('mobile-slide' if mobile else 'desktop-win')
        click(page.locator('#reviewBtn'));click(page.locator('#prev'));click(page.locator('#nextFrame'))
        assert f"步骤 {len(fixture['commands'])} /" in page.locator('.steps').inner_text()
        click(page.locator('#closeDialog'))
        page.reload();check_end(fixture)
        restart();assert page.locator('#throwNo').inner_text()=='投掷 / 01'
        if not mobile:
            for name in ['anchor-ridge','anchor-stream','camp-early','loss']:
                fx=load(name)
                for c in fx['commands']:cmd(c)
                check_end(fx);restart()
        click(page.locator('#rulesBtn'));assert '退 3 格' in page.locator('dialog').inner_text();click(page.locator('#closeDialog'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors,errors
        summaries.append({'viewport':page.viewport_size,'touch':mobile,'main':fixture['commands'],'result':fixture['steps'][-1]['message'],'persisted':True,'rewound':True,'restart':True,'errors':errors})
        context.close()
    (out/'browser.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2)+'\n')
    browser.close()
