from collections import Counter
from fractions import Fraction as F
import tempfile,subprocess,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
root=Path.cwd();tmp=Path(tempfile.mkdtemp())
srv=subprocess.Popen([sys.executable,'-Bu','voyage.py','--serve','0'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
url=srv.stdout.readline().strip().split()[-1]
def cross(c,s,i):
 times=[F(2),F(1,2),F(1)]
 topology=(len(c['vertices']),c['vertices'][0]['angle_turns'],c['components'][0]['genus'])
 assert topology==(1,3,2)
 assert len(set(c['vertices'][0]['corners']))==12 and c['components'][0]['chi']==-2
 assert F(c['time'])==times[i]/s and c['orbit']==[[2,1],None,[2]][i]
 x,y=map(F,[c['input']['x'],c['input']['y']]);where=2;t=F(0);im=c['input']
 for j,sg in enumerate(c['segments']):
  assert (sg['sheet'],F(sg['t0']),list(map(F,sg['from'])))==(where,t,[x,y])
  dt=min((1-x)/s,(1-y)/s,times[i]/s-t);t+=dt;x+=s*dt;y+=s*dt
  assert list(map(F,sg['to']))==[x,y] and F(sg['t1'])==t
  if x==1 and y==1: edge='vertex';target=None
  elif x==1: edge='R';target=im['h'][where-1];x=0
  elif y==1: edge='U';target=im['v'][where-1];y=0
  else: edge='return';target=2
  assert (sg['edge'],sg['next_sheet'])==(edge,target)
  where=target
 assert t==times[i]/s and c['word']==[['R','U'],[],['U','R']][i]
 assert c['unit_permutation']==[[2,1,3],None,[3,2,1]][i]
try:
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for mobile in (False,True):
   ctx=b.new_context(viewport={'width':390 if mobile else 1280,'height':844 if mobile else 900},has_touch=mobile,is_mobile=mobile)
   page=ctx.new_page(); page.goto(url);expect(page.locator('#time')).to_have_text('3')
   act=lambda loc:loc.tap() if mobile else loc.click()
   act(page.get_by_role('link',name='比较穿边次序'));expect(page.locator('#time')).to_have_text('2')
   ctx.set_offline(True)
   for speed in (1,2):
    act(page.locator(f'[data-speed="{speed}"]'))
    for i in (2,0,1):
     act(page.locator(f'[data-point="{i}"]'))
     with page.expect_download() as down: act(page.locator('#study-save'))
     path=tmp/'c.json';down.value.save_as(path)
     cert=json.loads(path.read_text());cross(cert,speed,i)
     if i==2 and speed==2:
      act(page.locator('header a[href="#log"]'));act(page.locator('#rows tr:nth-child(2) button'))
      box=page.locator('#tiles').bounding_box();step=page.locator('#step-count').bounding_box()
      assert box['y']>=0 and step['y']+step['height']<=page.viewport_size['height']
      print('study mobile',mobile,'replay tiles top, bottom',round(box['y']),round(box['y']+box['height']),'step bottom',round(step['y']+step['height']))
   ctx.set_offline(False);page.goto(url)
   with page.expect_file_chooser() as dialog:act(page.locator('#open'))
   dialog.value.set_files(path);expect(page.locator('#time')).to_have_text('1/4')
   expect(page.locator('#kind')).to_contain_text('顶点');expect(page.locator('#why')).to_contain_text('NE')
   with page.expect_download() as reopened:act(page.locator('#save'))
   assert json.loads(reopened.value.path().read_text())==cert
   page.select_option('#preset','diagonal');expect(page.locator('#time')).to_have_text('3')
   act(page.locator('header a[href="#log"]'));act(page.locator('#rows tr:nth-child(2) button'))
   box=page.locator('#tiles').bounding_box();step=page.locator('#step-count').bounding_box()
   assert box['y']>=0 and step['y']+step['height']<=page.viewport_size['height']
   print('free mobile',mobile,'replay tiles bottom',round(box['y']+box['height']),'6 exported certs matched, study-to-free roundtrip exact')
   ctx.close()
  b.close()
finally:
 srv.terminate();srv.wait(timeout=3)
