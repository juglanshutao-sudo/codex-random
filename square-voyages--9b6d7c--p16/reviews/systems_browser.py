import sys, tempfile, json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(tempfile.mkdtemp()); url=sys.argv[1]
with sync_playwright() as lib:
 browser=lib.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for mobile in (False,True):
  viewport={'width':390 if mobile else 1280,'height':844 if mobile else 900}
  page=browser.new_page(viewport=viewport,has_touch=mobile,is_mobile=mobile)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  act=lambda sel: page.locator(sel).tap() if mobile else page.locator(sel).click()
  page.goto(url);expect(page.locator('#time')).to_have_text('3')
  for preset,t in [('horizontal','2'),('short','1'),('diagonal','3')]:
   page.select_option('#preset',preset);expect(page.locator('#time')).to_have_text(t)
  for i in range(1,7):
   act('#next');expect(page.locator('#step-count')).to_have_text(f'{i+1} / 7')
  print('mobile',mobile,'last',page.locator('#step-line').inner_text(),page.locator('#step-coord').inner_text(),flush=True)
  assert page.locator('#next').is_disabled()
  act('header a');act('#rows tr:nth-child(2) button')
  expect(page.locator('#step-count')).to_have_text('2 / 7')
  m=page.locator('#tiles').bounding_box();visible=m['y']+m['height']>0 and m['y']<viewport['height']
  print('log replay: diagram visible',visible,'diagram bottom',round(m['y']+m['height']),'scroll Y',page.evaluate('scrollY'),flush=True)
  page.locator('#x').fill('1/4');page.locator('#y').fill('3/4');page.locator('#dx').fill('-2');page.locator('#dy').fill('2')
  act('button.launch');expect(page.locator('#time')).to_have_text('1/8')
  expect(page.locator('#why')).to_contain_text('NW')
  act('#topology summary');expect(page.locator('#proof')).to_contain_text('亏格 2')
  with page.expect_download() as down: act('#save')
  out=root/('mobile.json' if mobile else 'desktop.json');down.value.save_as(out)
  cert=json.loads(out.read_text());assert cert['time']=='1/8' and cert['vertex']['corner']=='NW'
  page.select_option('#preset','short');expect(page.locator('#time')).to_have_text('1')
  with page.expect_file_chooser() as opened: act('#open')
  opened.value.set_files(out);expect(page.locator('#time')).to_have_text('1/8');expect(page.locator('#dx')).to_have_value('-2')
  page.locator('#h').fill('1 1 3');act('button.launch');expect(page.locator('#error')).to_contain_text('恰好一次')
  assert not errors and page.evaluate('document.documentElement.scrollWidth===innerWidth')
  print('download roundtrip + invalid permutation + topology + horizontal overflow',True,flush=True)
  page.close()
 browser.close()
