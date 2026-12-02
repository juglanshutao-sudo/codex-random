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
  # Decode the published standalone SVG files, including every generation.
  proof=p.evaluate("""async (name)=>{
    const image=async (suffix)=>{const im=new Image();im.src='works/'+name+suffix+'.svg';await im.decode();return im};
    const [art,gen]=await Promise.all([image(''),image('-lineage')]);
    const c=document.createElement('canvas');c.width=gen.width;c.height=gen.height;
    const ctx=c.getContext('2d');ctx.drawImage(gen,0,0);
    const visible=recipe.stages.map((id,i)=>{
      const pix=ctx.getImageData(76+152*i-12,68,24,24).data;
      let n=0;for(let k=0;k<pix.length;k+=4)if(pix[k]!==23||pix[k+1]!==43||pix[k+2]!==42)n++;
      return n;
    });
    return [art.width,art.height,gen.width,gen.height,visible];
  }""",name)
  assert proof[:4]==[720,540,152*len(rd['stages']),180] and min(proof[4])>100
  print('published SVG plate + lineage decoded',name,'visible stages',len(proof[4]))
  print('stable interior samples',name,checked,'mismatches',0)
  # Independent forward construction: centre of the first named pupil instance in slice 2.
  import math
  route=['cane','field','animal']+(['wing'] if name=='moth' else [])+['iris','pupil']
  edges=[next(c for c in rd['nodes'][parent]['children'] if c['ref']==child) for parent,child in zip(route,route[1:])]
  l=rd['layout'][1]
  x,y=0,0
  for c in reversed([dict(x=l['x'],y=l['y'],sx=l['r'],sy=l['r'],angle=l['angle'])]+edges):
   t=math.radians(c['angle']);a,b=x*c['sx'],y*c['sy']
   x,y=c['x']+a*math.cos(t)-b*math.sin(t),c['y']+a*math.sin(t)+b*math.cos(t)
  rect=p.locator('#print').bounding_box()
  p.locator('#print').click(position={'x':x/720*rect['width'],'y':y/540*rect['height']})
  assert p.locator('#slice').input_value()=='1'
  assert p.locator('#node').input_value()=='pupil',p.locator('#probeTitle').inner_text()
  assert p.locator('#branch button').all_text_contents()==[rd['nodes'][node]['label'] for node in route]
  print('optical pick',name,'slice 2; editor nodes',len(rd['nodes']),'actual ancestry', '/'.join(route))
  p.locator('#branch button').nth(-2).click()
  assert p.locator('#node').input_value()=='iris'
  p.locator('#print').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Enter')
  assert p.locator('#probePanel').is_visible()
  if name=='moth':
   p.locator('#inspection').scroll_into_view_if_needed()
   p.locator('#inspection').screenshot(path=str(out/'evidence/provenance.png'))
  p.locator('#arrange summary').click()
  p.locator('#posX').fill('0');p.locator('#placeForm button').click()
  assert '超出' in p.locator('#placementError').inner_text()
  assert p.evaluate('recipe.layout[1].x')==l['x']
  p.locator('#posX').fill(str(l['x']+5));p.locator('#radius').fill(str(l['r']-3));p.locator('#placeForm button').click()
  assert p.evaluate('recipe.layout[1].x')==l['x']+5
  # Restore this plate for subsequent export/round-trip checks.
  p.locator('#posX').fill(str(l['x']));p.locator('#radius').fill(str(l['r']));p.locator('#placeForm button').click()
  p.locator('#arrange summary').click()
 p.locator('[data-kind=owl]').click();p.wait_for_function("recipe.id==='owl'")
 p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(100)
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
 # V2 regression: legal reference names ending in _clip must render the child.
 special=dict(j,stages=['core_clip','core'],root='core')
 special['nodes']={'core_clip':dict(label='芯',fill='#1166cf',children=[]),'core':dict(label='壳',fill='#f1a030',children=[dict(ref='core_clip',x=0,y=0,sx=.4,sy=.4,angle=0)])}
 def upload(obj,name):
  p.locator('#open').set_input_files(dict(name=name,mimeType='application/json',buffer=json.dumps(obj).encode()))
 upload(special,'clip-case.json');p.wait_for_function("document.getElementById('status').textContent.includes('clip-case.json')")
 with p.expect_download() as d:p.locator('#png').click()
 from PIL import Image
 im=Image.open(d.value.path()).convert('RGB');l=special['layout'][0]
 assert im.getpixel((int(2*l['x']),int(2*l['y'])))==(17,102,207)
 special['stages']=['core_clip'];upload(special,'bad-lineage.json');p.locator('#error').wait_for()
 assert '谱系' in p.locator('#error').inner_text() and p.evaluate("recipe.stages.length")==2
 print('valid ID core_clip at PNG centre = (17,102,207); false lineage rejected with prior recipe preserved')
 p.set_viewport_size({'width':390,'height':844});p.emulate_media(reduced_motion='reduce')
 p.reload();p.locator('#print svg').wait_for()
 assert p.evaluate('document.body.scrollWidth<=innerWidth')
 p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(150)
 p.screenshot(path=str(out/'evidence/mobile.png'))
 p.locator('#print').focus();p.keyboard.press('Enter')
 p.locator('#color').fill('#143c91');p.wait_for_timeout(120)
 p.locator('#miniEditor').scroll_into_view_if_needed()
 assert p.locator('#miniEditor').is_visible()
 assert p.locator('#miniDetail').evaluate('img=>img.complete && img.naturalWidth>0')
 print('mobile local preview decoded after keyboard pick and color edit')
 p.screenshot(path=str(out/'evidence/mobile-edit.png'))
 assert not errors,errors
 print('Chromium',browser.version,'desktop 1280x900; mobile 390x844; errors',errors)
 browser.close();server.shutdown()
