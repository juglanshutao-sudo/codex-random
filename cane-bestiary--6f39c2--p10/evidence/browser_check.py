from pathlib import Path
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from PIL import Image
import argparse,json,tempfile,os,shutil
parser=argparse.ArgumentParser()
parser.add_argument('--capture',action='store_true',help='refresh works/*.png and evidence captures')
args=parser.parse_args()
scratch=tempfile.TemporaryDirectory()
out=Path.cwd() if args.capture else Path(scratch.name)
(out/'works').mkdir(exist_ok=True);(out/'evidence').mkdir(exist_ok=True)
base=Path.cwd()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server, sync_playwright() as pw:
 Thread(target=server.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(server.server_port)
 browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
 p=browser.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
 errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
 p.goto(url);p.locator('#print svg').wait_for()
 for name in ('owl','moth','ray'):
  p.locator('[data-kind='+name+']').click()
  p.wait_for_function('v=>recipe.id===v',arg=name)
  with p.expect_download() as d:p.locator('#png').click()
  target=out/'works'/(name+'.png');d.value.save_as(target)
  im=Image.open(target).convert('RGB')
  assert im.size==(1440,1080)
  rd=json.loads((base/'recipes'/(name+'.json')).read_text())
  palette=[tuple(bytes.fromhex(n['fill'][1:])) for n in rd['nodes'].values()]
  counts=dict((rgb,c) for c,rgb in im.getcolors(2000000))
  print(name,'bytes',target.stat().st_size,'plate palette min occurrence',min(counts.get(c,0) for c in palette))
  assert min(counts.get(c,0) for c in palette)>25
  # Compare the inverse point sampler with the independently rasterized SVG.
  samples=p.evaluate('''() => {const pts=[]; const l=recipe.layout[0],t=l.angle*Math.PI/180;
    for(let y=-.9;y<.91;y+=.07) for(let x=-.90;x<.91;x+=.07) {
      const px=Math.floor(2*(l.x+l.r*(x*Math.cos(t)-y*Math.sin(t))));
      const py=Math.floor(2*(l.y+l.r*(x*Math.sin(t)+y*Math.cos(t))));
      let dx=(px/2+.25-l.x)/l.r,dy=(py/2+.25-l.y)/l.r;
      const val=Cane.sample(recipe,recipe.root,dx*Math.cos(t)+dy*Math.sin(t),-dx*Math.sin(t)+dy*Math.cos(t));
      if(val)pts.push([px,py,val]);} return pts;}''')
  checked=0
  for x,y,color in samples:
   region=[im.getpixel((x+i,y+j)) for i,j in ((0,0),(0,1),(0,-1),(1,0),(-1,0))]
   if len(set(region))>1:continue  # antialias boundaries excluded
   assert region[0]==tuple(bytes.fromhex(color[1:])),(name,x,y,region,color)
   checked+=1
  assert checked>=250
  print('stable interior samples',name,checked,'mismatches',0)
 p.locator('[data-kind=owl]').click();p.wait_for_function("recipe.id==='owl'")
 p.screenshot(path=str(out/'evidence/desktop.png'))
 p.locator('#stages button').nth(1).click()
 p.locator('#color').fill('#ef5294')
 p.locator('#bundle summary').click()
 p.locator('#child').select_option('1')
 p.locator('#childAngle').focus();p.keyboard.press('ArrowRight')
 p.locator('#childScale').focus();p.keyboard.press('ArrowLeft')
 p.locator('#slice').select_option('1');p.locator('#angle').focus();p.keyboard.press('ArrowRight')
 p.wait_for_timeout(150)
 p.locator('summary').last.click()
 with p.expect_download() as d:p.locator('#save').click()
 data=Path(d.value.path()).read_bytes();j=json.loads(data)
 assert j['nodes']['iris']['fill']=='#ef5294' and j['layout'][1]['angle']==25
 assert j['nodes']['iris']['children'][1]['angle']==1
 assert abs(j['nodes']['iris']['children'][1]['sx']-.719)<.000001
 with p.expect_download() as d:p.locator('#svg').click()
 assert b'#ef5294' in Path(d.value.path()).read_bytes()
 p.locator('#open').set_input_files(dict(name='trial.json',mimeType='application/json',buffer=data))
 p.wait_for_function("document.getElementById('status').textContent.includes('trial.json')")
 bad=j.copy();bad['root']='absent'
 p.locator('#open').set_input_files(dict(name='bad.json',mimeType='application/json',buffer=json.dumps(bad).encode()))
 p.locator('#error').wait_for()
 assert p.evaluate("recipe.nodes.iris.fill")=='#ef5294'
 print('GUI: 3 PNG, SVG, shared color, affine child rotation/reduction, plate rotation, JSON export/import, invalid input preservation passed.')
 p.set_viewport_size({'width':390,'height':844});p.emulate_media(reduced_motion='reduce')
 p.reload();p.locator('#print svg').wait_for()
 assert p.evaluate('document.body.scrollWidth<=innerWidth')
 p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(150)
 p.screenshot(path=str(out/'evidence/mobile.png'))
 assert not errors,errors
 print('Chromium',browser.version,'desktop 1280x900; mobile 390x844; errors',errors)
 browser.close();server.shutdown()
