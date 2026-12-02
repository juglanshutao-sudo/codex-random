from pathlib import Path
import base64,sys,wave
import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter1d
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve(); out=Path(__file__).parent
paths=sorted((root/'release/plates').glob('*.png'))
def plate(path): return np.asarray(Image.open(path).convert('L')).reshape(8000,12,96).transpose(1,0,2).reshape(-1,96)
def samples(ps):
 x=np.concatenate([plate(path).mean(1)/255 for path in ps])
 smooth=uniform_filter1d(x,3,mode='nearest')
 return np.rint(np.clip((smooth-uniform_filter1d(smooth,401,mode='nearest'))*1.8,-1,1)*32767).astype('int16')
def wav(path):
 with wave.open(str(path)) as w:
  assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(8000,1,2)
  return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
master=wav(root/'release/slit-orchestra.wav')
calc=samples(paths);diff=np.abs(master.astype(int)-calc)
assert len(master)==288000 and diff.max()<=1
print('master independent pixels/PCM:',len(master),'max delta',diff.max(),'peak/RMS per act',[(int(abs(x.astype(int)).max()),round(np.mean(x.astype(float)**2)**.5,1)) for x in np.split(master,3)])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
 page=b.new_page(viewport={'width':390,'height':940},accept_downloads=True)
 page.set_content((root/'release/listen.html').read_text()); page.wait_for_function("!document.querySelector('#apply').disabled")
 for i,offset in enumerate([.120,1.255,.495]):
  page.locator('.act').nth(i).click()
  assert f'{(12*i+offset):.3f}' in page.locator('#location').inner_text()
  raw=page.locator('#lens').evaluate("""c=>btoa(String.fromCharCode(...c.getContext('2d').getImageData(0,0,256,96).data.filter((v,i)=>i%4===0)))""")
  r=int(np.floor(((12*i+offset)-12*i)*8000));actual=np.frombuffer(base64.b64decode(raw),'u1').reshape(96,256).T
  # Accept a one-row timestamp rounding difference at the three-decimal display precision.
  expected=plate(paths[i]); shifts=[k for k in range(r-1,r+2) if np.array_equal(actual,expected[k:k+256])]
  assert shifts;print('movement',i+1,'exact source crop starts at row',shifts)
 page.locator('#play').click();page.wait_for_function("!document.querySelector('#audio').paused && document.querySelector('#audio').currentTime>24.12")
 page.locator('#play').click();assert page.locator('#audio').evaluate('v=>v.paused')
 page.locator('#bench summary').click()
 page.locator('#seek').fill('23.8');page.locator('#operation').select_option('comb');page.locator('#apply').click()
 page.wait_for_function("document.querySelector('#audio').currentTime>23.7")
 print('boundary edit',page.locator('#notice').inner_text())
 for target,name in [('saveplate','plate.png'),('savewav','edited.wav')]:
  with page.expect_download() as d: page.locator('#'+target).click()
  d.value.save_as(out/name)
 changed=plate(out/'plate.png')
 old=plate(paths[1]);start=94400
 assert np.array_equal(old[:start],changed[:start])
 assert np.all(changed[start:]==np.where(np.arange(1600)[:,None]%32<16,255,0))
 pcm=wav(out/'edited.wav'); check=samples([paths[0],out/'plate.png',paths[2]])
 delta=np.max(np.abs(pcm.astype(int)-check))
 nd=np.flatnonzero(pcm!=master)
 assert delta<=1 and nd[0]>=190400-201 and nd[-1]<192000+201
 print('browser PNG and edit WAV agreement',delta,'changed PCM first/last',nd[[0,-1]].tolist())
 page.locator('#undo').click();assert page.locator('#savewav').is_disabled()
 print('restore:',page.locator('#notice').inner_text());b.close()
