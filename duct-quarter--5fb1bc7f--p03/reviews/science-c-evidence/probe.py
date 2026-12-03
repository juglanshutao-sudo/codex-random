"""Run from the project root. Operations use the site's own server and an actual Chromium page."""
import csv,io,json,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
server=subprocess.Popen([sys.executable,'-B','serve.py','--port','0'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
evidence=Path(sys.argv[1])
try:
 url=server.stdout.readline().strip()
 with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1250,'height':860})
    page.goto(url)
    ready=page.get_by_text('已计算 · 可保存此次条件与曲线')
    ready.wait_for()
    for inlet,outlet,threshold in [(1,4,5),(1,3,25),(3,1,25),(3,1,25.00000001),(1,1,5),(4,1,5)]:
      for name,v in [('inlet_cm2',inlet),('outlet_cm2',outlet),('threshold_pct',threshold)]: page.locator('#'+name).fill(str(v))
      page.get_by_text('计算反射谱').click()
      ready.wait_for()
      rows=page.locator('#rows tr').all_inner_texts()
      with page.expect_download() as c:page.locator('#csv').click()
      stream=Path(c.value.path()).read_text()
      data=list(csv.DictReader(io.StringIO(stream)))
      print('area pair/threshold',inlet,outlet,threshold,'band',page.locator('#band').inner_text(),'rows',rows,'csv',len(data),data[180]['direct_R_power'])
      if (inlet,outlet,threshold)==(3,1,25):
        page.screenshot(path=evidence/'threshold-reversal.png',full_page=True)
        with page.expect_download() as cfg: page.locator('#save').click()
        opened=Path(cfg.value.path()).read_bytes()
        page.reload()
        ready.wait_for()
        page.locator('#open').set_input_files({'name':'case.json','mimeType':'application/json','buffer':opened})
        page.wait_for_function("document.querySelector('#inlet_cm2').value==='3'")
        print('reopened direct',page.locator('#rows tr').nth(2).inner_text(),'diagram',page.locator('.duct').get_attribute('aria-label'))
    browser.close()
finally:server.terminate();server.wait()
