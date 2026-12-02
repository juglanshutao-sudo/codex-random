"""Operate the normal offline entry point, save/download/reopen and print a PDF."""
from pathlib import Path
import csv,json
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parent
OUT=BASE/'evidence'
def fetch(page,selector,dest):
    with page.expect_download() as dl: page.locator(selector).click()
    dl.value.save_as(str(dest))
def open_app(page):
    # The managed browser disallows local URL navigation. Hydrate the actual
    # HTML with its own local assets, without changing the application code.
    page.goto("about:blank")
    html=(BASE/"index.html").read_text().replace('<link rel="stylesheet" href="style.css">',"<style>"+(BASE/"style.css").read_text()+"</style>")
    for name in ["model.js","artwork.js","app.js"]:
        html=html.replace(f'<script src="{name}"></script>',"<script>"+(BASE/name).read_text()+"</script>")
    page.set_content(html)
if __name__ == '__main__':
 with sync_playwright() as pw:
    import os
    args={'args':['--disable-crashpad-for-testing','--no-sandbox']}
    if os.environ.get('CHROMIUM_BIN'):args['executable_path']=os.environ['CHROMIUM_BIN']
    b=pw.chromium.launch(**args)
    page=b.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    open_app(page);page.evaluate("document.fonts.ready")
    assert '5 个需校对' in page.locator('#summary').inner_text()
    page.click('#worst');page.screenshot(path=OUT/'desktop.png')
    initial=page.locator('#result').inner_text();assert '2.4 mm' in initial
    page.locator('[data-index="2"]').click()
    page.select_option('#feature','shore')
    page.fill('#ri','37')
    page.locator('#edit button.primary').click()
    assert '0 个需校对' in page.locator('#summary').inner_text()
    fetch(page,'#save',OUT/'repaired.json')
    open_app(page);assert '5 个需校对' in page.locator('#summary').inner_text()
    page.set_input_files('#file',OUT/'repaired.json')
    page.wait_for_function("document.querySelector('#summary').textContent.includes('0 个需校对')")
    fetch(page,'#csv',OUT/'seams.csv')
    with open(OUT/'seams.csv') as f: rows=list(csv.DictReader(f))
    assert len(rows)==90 and all(r['status']=='pass' for r in rows)
    page.set_input_files('#file',{'name':'broken.json','mimeType':'application/json','buffer':b'{bad'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('未更改工程')")
    assert '0 个需校对' in page.locator('#summary').inner_text()
    page.evaluate('window.print=()=>{}')
    page.click('#print')
    page.pdf(path=OUT/'estuary-a4.pdf',prefer_css_page_size=True,print_background=True)
    page.locator('details').last.click()
    page.click('#blank');page.pdf(path=OUT/'blank-a4.pdf',prefer_css_page_size=True,print_background=True)
    page.set_viewport_size({'width':390,'height':844});open_app(page)
    page.click('#worst');page.click('#shuffle')
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.evaluate('scrollTo(0,0)');page.screenshot(path=OUT/'mobile.png')
    page.click('#add');assert page.locator('.card').count()==7
    page.on('dialog',lambda dlg:dlg.accept())
    page.click('#remove');assert page.locator('.card').count()==6
    page.click('#fresh');assert page.locator('.card').count()==1
    page.click('#add');assert '2 个有向接缝' in page.locator('#summary').inner_text()
    page.set_input_files('#scanFile',BASE/'examples'/'scan.png')
    page.wait_for_selector('#detach')
    fetch(page,'#save',OUT/'scan-roundtrip.json')
    open_app(page);page.set_input_files('#file',OUT/'scan-roundtrip.json')
    page.wait_for_function("document.querySelector('#summary').textContent.includes('2 个有向接缝')")
    assert page.locator('#deck image').count()==1 and not errors,errors
    print(json.dumps(dict(chromium=b.version,viewport=[[1280,900],[390,844]],original_bad=5,repaired_bad=0,
                    csv_rows=len(rows),reopen='geometry + embedded PNG',broken_json='retained prior project',
                    actions=['select','repair','export CSV','save','reopen','shuffle','create','delete','import PNG','print deck and blank'],
                    page_errors=errors),ensure_ascii=False,indent=2))
    b.close()
