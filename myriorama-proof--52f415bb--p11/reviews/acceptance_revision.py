"""Independently operate Chromium, use closed form physical expectations and version-one file recovery."""
import copy,json,math,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path.cwd();work=Path(sys.argv[1]);work.mkdir(exist_ok=True,parents=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--disable-crashpad-for-testing','--no-sandbox'])
 p=b.new_page(viewport={'width':1280,'height':900})
 html=(root/'index.html').read_text().replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text()+'</style>')
 for n in ('model.js','artwork.js','app.js'):html=html.replace(f'<script src="{n}"></script>','<script>'+(root/n).read_text()+'</script>')
 p.set_content(html);print('Chromium',b.version)
 def upload(d):
  p.set_input_files('#file',dict(name='own.json',mimeType='application/json',buffer=json.dumps(d).encode()))
  p.wait_for_function("(n)=>document.querySelector('#status').textContent.includes('已打开 '+n)",arg=d['title'])
 def save(selector,name):
  with p.expect_download() as dl:p.click(selector)
  dl.value.save_as(work/name);return json.loads((work/name).read_text())
 d=json.loads((root/'examples/estuary.json').read_text())
 d['cards']=d['cards'][:1];d['cards'][0]['lines']['shore']['left']=42
 for height in (0,72):
  d['title']=f'创建边界{height}';d['layers'][1]['base']=height
  # Keep the original 37 mm on its right edge for the direction test; with boundary base the values differ.
  upload(d);p.click('#add')
  assert (p.locator('#pA').input_value(),p.locator('#pB').input_value())==('0','1')
  direct=abs(37-height);reverse=abs(42-height)
  assert f'标称 {direct} mm' in p.inner_text('#result')
  p.select_option('#pA','1');assert f'标称 {reverse} mm' in p.inner_text('#result')
  output=save('#save',f'created-{height}.json');v=output['cards'][1]['lines']['shore']
  assert v['mid']==v['left']==v['right']==height
  output['title']+='重开';upload(output)
  assert p.locator('.card').count()==2
  print('add, reverse, file reopen: height',height,'raw gaps',direct,reverse,'saved mid',v['mid'])
 d['title']='复现原始方向';d['layers'][1]['base']=37;upload(d);p.click('#add');assert '标称 5 mm' not in p.inner_text('#result');p.select_option('#pA','1');assert '标称 5 mm' in p.inner_text('#result');print('original 37 mm witness now 0 then 5')
 legacy=copy.deepcopy(output);legacy['title']='V1恢复';legacy['cards'][1]['lines']['shore']['mid']=72+4*math.sin(1)
 upload(legacy);restored=save('#save','restored.json');assert restored['cards'][1]['lines']['shore']['mid']==72;print('reopened version-one erroneous height',legacy['cards'][1]['lines']['shore']['mid'],'as 72')
 d['title']='双刀试样';d['cards']*=2;d['cards']=copy.deepcopy(d['cards'])
 d['cards'][1]=copy.deepcopy(d['cards'][1])
 d['cards'][0]['name']='A';d['cards'][1]['name']='B';d['cut']=.5;d['tolerance']=1;d['angle']=70
 for c in d['cards']:
  v=c['lines']['shore'];v.update(left=37,right=37,mid=37,ls=0,rs=0)
 d['cards'][0]['lines']['shore'].update(right=37.2,rs=1)
 d['cards'][1]['lines']['shore']['ls']=-.25
 upload(d);p.locator('details').last.locator('summary').click()
 prior=(.5,1,70)
 for i,now in enumerate([(1,1,70),(1,1.45,70),(1,1.45,55),(1,1.45,61)]):
  for field,value in zip(('cut','tol','angle'),now):p.fill('#'+field,str(value))
  p.click('#settings button');out=save('#changeExport',f'edit{i}.json')
  r=next((j,c) for j,c in enumerate(out['changes']) if c['ai']==0 and c['bi']==1 and c['prior']['key']=='shore')
  j,c=r;p.select_option('#changedPair',str(j))
  for ix,(state,limits) in enumerate(zip(('prior','current'),(prior,now))):
   z=c[state];cut,tol,ang=limits;gap=.2+1.25*cut;angle=math.degrees(math.atan(1)-math.atan(-.25));bad=gap>tol+1e-9 or angle>ang+1e-9
   assert abs(z['gap']-gap)<1e-12 and abs(z['angle']-angle)<1e-12 and z['bad']==bad
   assert abs(z['nominal']-.2)<1e-12 and abs(z['da'])==abs(z['db'])==cut
   assert abs(abs((37.2+z['da'])-(37-.25*z['db']))-gap)<1e-12
   assert p.locator('#readings .reading').nth(ix).locator('strong').inner_text().endswith('需校对' if bad else '合格')
   assert out[['before_limits','after_limits'][ix]]==dict(cut=cut,tolerance=tol,angle=ang)
   assert out[['before_failed','after_failed'][ix]]==int(bad)
  print(i,'settings',prior,'=>',now,'failed',out['before_failed'],'=>',out['after_failed'],'gap',c['prior']['gap'],c['current']['gap'],'angle',round(c['current']['angle'],5))
  prior=now
 p.fill('#tol','2');p.click('#settings button');print('unchanged states after loosening only',p.inner_text('#revisionCounts'),'export buttons',p.locator('#changeExport').count())
 b.close()
