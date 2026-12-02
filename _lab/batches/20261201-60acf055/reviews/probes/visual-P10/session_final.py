from pathlib import Path
import sys, tempfile, json, hashlib, subprocess, copy
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve(); out=Path(__file__).parent
def digest(data):return hashlib.sha256(data).hexdigest()
source=sorted((root/'release/plates').glob('*.png'));recipe={'format':'slit-orchestra/1','sources':[digest(p.read_bytes()) for p in source],'cursor':285600,'cuts':[{'movement':0,'from':0,'to':1000,'tool':'mute'},{'movement':2,'from':93600,'to':96000,'tool':'comb'},{'movement':2,'from':94800,'to':95400,'tool':'mute'}]}
with tempfile.TemporaryDirectory(dir=out) as scratch,sync_playwright() as pw:
 work=Path(scratch);good=work/'good.json';good.write_text(json.dumps(recipe))
 replay=[sys.executable,'-B',str(root/'session_render.py')]
 print(subprocess.check_output(replay+[str(good),str(root/'release/plates'),str(work/'replayed')],text=True).strip())
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
 page=browser.new_page(accept_downloads=True)
 def open_page():
  page.set_content((root/'release/listen.html').read_text());page.locator('#bench summary').click()
  page.wait_for_function("!document.querySelector('#sessionOpen').disabled")
 def read_file(path):
  page.locator('#sessionOpen').set_input_files(path)
 def save(button):
  with page.expect_download() as d:page.locator('#'+button).click()
  return Path(d.value.path()).read_bytes()
 open_page();read_file(good)
 page.wait_for_function("document.querySelector('#notice').textContent.startsWith('Opened 3 cuts') && Math.abs(document.querySelector('audio').currentTime-35.7)<.001")
 old=save('savewav');match=(work/'replayed/edited.wav').read_bytes();assert old==match
 print('browser and CLI WAV SHA-256',digest(old))
 for name,modify,message in [('bad-source',lambda o:o['sources'].__setitem__(0,'0'*64),'does not match'),('bad-cut',lambda o:o['cuts'][-1].__setitem__('from',98000),'Invalid cut')]:
  bad=copy.deepcopy(recipe);modify(bad);badpath=work/(name+'.json');badpath.write_text(json.dumps(bad))
  read_file(badpath);page.wait_for_function("s => document.querySelector('#notice').textContent.includes(s)",arg=message)
  assert save('savewav')==old
  cp=subprocess.run(replay+[str(badpath),str(root/'release/plates'),str(work/name)],capture_output=True,text=True)
  assert cp.returncode==2 and not (work/name).exists()
  print(name,'retained exact active WAV, CLI rejected:',cp.stderr.strip())
 junk=work/'broken.json';junk.write_text('{');read_file(junk);page.wait_for_function("document.querySelector('#notice').textContent.startsWith('Session kept.') && !document.querySelector('#notice').textContent.includes('Invalid cut')")
 assert save('savewav')==old
 print('malformed JSON preserved exact edit')
 records=json.loads(save('sessionSave'));assert records==recipe
 page.close();page=browser.new_page(accept_downloads=True);open_page();read_file(good)
 page.wait_for_function("document.querySelector('#notice').textContent.startsWith('Opened 3 cuts')")
 assert save('savewav')==old
 page.locator('#cue').select_option('1')
 for button,mode in [('listenA','MASTER'),('listenB','EDIT')]:
  page.locator('#'+button).click();page.wait_for_function('m => !document.querySelector("audio").paused && document.querySelector("#reel").textContent.includes(m)',arg=mode)
  assert '35.600–36.000' in page.locator('#notice').inner_text()
  page.wait_for_function('document.querySelector("audio").paused && document.querySelector("audio").currentTime>=35.99',timeout=5000)
  print(mode,'audition bounded at 35.600–36.000 s')
 browser.close()
