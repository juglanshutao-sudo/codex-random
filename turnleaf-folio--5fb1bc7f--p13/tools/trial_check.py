"""Exercise the downloadable record with synthetic observations; no paper trial implied."""
import json,os,shutil,tempfile
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_check import ROOT,serve
from registration import sensitivity
OUT=ROOT/"evidence/v3"
def run():
    p=json.loads((ROOT/'exports/recipe.json').read_text())
    simulations=[]
    for x,y,scale in [(0,0,50),(1,1,50),(0,5,50),(0,-5,50),(4,3,49),(0,0,48)]:
        report=sensitivity(ROOT/'exports/duplex.pdf',ROOT/'exports/recipe.json',x,y,scale)
        affected=[q for q in report.pop('by_cell') if q['intersects_boundary']]
        simulations.append(report|{'affected':affected})
    assert [s["at_risk"] for s in simulations]==[0,0,6,6,0,5]
    (OUT/'registration.json').write_text(json.dumps(simulations,ensure_ascii=False,indent=2)+'\n')
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp,serve(ROOT) as url,sync_playwright() as pw:
        d=Path(tmp);browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        pg=browser.new_page(viewport={'width':1000,'height':980})
        pg.goto(url+'index.html');pg.locator('#exportBtn').click()
        with pg.expect_download() as ev:pg.locator('[data-out=trial]').click()
        path=d/'trial.html';ev.value.save_as(path)
        assert path.read_bytes()==(ROOT/'exports/trial.html').read_bytes()
        trial=browser.new_page(viewport={'width':1000,'height':980})
        trial.set_content(path.read_text());trial.evaluate("document.fonts.ready")
        trial.locator('#save').click();assert '来源' in trial.locator('#status').inner_text()
        trial.locator('#kind').select_option('paper');trial.locator('#save').click()
        assert '纸张' in trial.locator('#status').inner_text()
        trial.locator('#kind').select_option('digital')
        for key,value in [('stock','屏幕测试页'),('frontRuler','50'),('backRuler','50'),('dx','0'),('dy','5'),('note','合成输入，未实际印刷')]:trial.locator('#'+key).fill(value)
        for idx in [3,4]:
            trial.locator('#state').select_option(str(idx))
            for r,row in enumerate(p['states'][idx]['lines']):
                for c,word in enumerate(row):
                    if idx==4 and (r,c)==(1,1):word='□'
                    if idx==4 and (r,c)==(2,1):word='错'
                    trial.locator('[data-pos="'+f"{idx}.{r}.{c}"+'"]').fill(word)
        trial.locator('#grade').click();counts=trial.locator('#counts').inner_text()
        for token in ['相符 16','遮挡 1','错读 1','未读 27']:assert token in counts
        trial.screenshot(path=OUT/'trial-desktop.png',full_page=True)
        with trial.expect_download() as ev:trial.locator('#save').click()
        record=OUT/'sample-digital.json';ev.value.save_as(record)
        data=json.loads(record.read_text());assert data['measurements']['kind']=='digital'
        summary=Counter(x['result'] for x in data['results'])
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True)
        mobile.set_content(path.read_text());mobile.locator('#load').set_input_files(record)
        assert '已重开' in mobile.locator('#status').inner_text()
        mobile.locator('#grade').click();assert mobile.locator('#counts').inner_text()==counts
        mobile.locator('#order').scroll_into_view_if_needed()
        mobile.screenshot(path=OUT/'trial-mobile.png')
        assert not mobile.evaluate("document.documentElement.scrollWidth>innerWidth")
        data['project']['title']='另一册';foreign=d/'invalid.json';foreign.write_text(json.dumps(data))
        mobile.locator('#load').set_input_files(foreign)
        assert '不属于' in mobile.locator('#status').inner_text()
        print(json.dumps({'type':'digital synthetic browser exercise','input_states':['L→R','R→L'],'source_required':True,'physical_measurements_required':True,'observations':summary,'reopen_mobile':True,'foreign_record_rejected':True,'digital_conditions':len(simulations),'physical_trials':0},ensure_ascii=False,indent=2))
        browser.close()
if __name__=='__main__':run()
