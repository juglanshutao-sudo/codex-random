"""Exercise the offline web app; supply an HTTP origin and an output directory."""
import argparse, json
from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil

parser=argparse.ArgumentParser()
parser.add_argument("origin")
parser.add_argument("output",type=Path)
args=parser.parse_args()
out=args.output
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    results=[]
    for label,width,height,touch in [('desktop',1220,870,False),('mobile',390,844,True)]:
        ctx=browser.new_context(viewport=dict(width=width,height=height),has_touch=touch,is_mobile=touch,reduced_motion='reduce')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(args.origin+'/index.html')
        if touch:page.locator('#level').select_option('1')
        act=lambda sel: page.locator(sel).tap() if touch else page.locator(sel).click()
        act('#hint')
        assert page.locator('#tag').inner_text()=='强制对'
        page.screenshot(path=out/(label+'.png'),full_page=True)
        old=page.locator('#progress').inner_text()
        act('#apply');new=page.locator('#progress').inner_text()
        assert old!=new
        page.reload();assert page.locator('#progress').inner_text()==new
        act('#undo');assert page.locator('#progress').inner_text()==old
        page.locator('[data-i="0"]').focus();page.keyboard.press('ArrowRight')
        assert page.evaluate('document.activeElement.dataset.i')=='1'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        steps=0
        while True:
            act('#hint')
            if page.locator('#apply').is_hidden():break
            act('#apply');steps+=1
            assert steps<30
        act('#submit');assert page.locator('#tag').inner_text()=='核验通过'
        page.reload();assert page.locator('#tag').inner_text()=='已核验'
        act('#restart');assert page.locator('#progress').inner_text()==old
        act('#undo');act('#submit');assert page.locator('#tag').inner_text()=='核验通过'
        act('#paper');page.wait_for_url('**/paper.html?*');page.locator('#solved .cell').first.wait_for();assert page.locator('#solved .cell').count()==(25 if touch else 16)
        if not touch:page.pdf(path=str(out/'perihelion.pdf'),prefer_css_page_size=True,print_background=True)
        assert not errors,errors
        results.append(dict(view=label,width=width,height=height,touch=touch,steps=steps,persisted=True,undo=True,submit=True,print=True))
        ctx.close()
    print(json.dumps(results,indent=2))
    browser.close()
