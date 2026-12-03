import pathlib,json,http.server,functools,threading,subprocess
import numpy as np
from playwright.sync_api import sync_playwright
root=pathlib.Path.cwd();d=next(root.glob('*1369b9aa2b--p11'));out=root/'_lab/batches/20261202-1369b9aa2b/reviews/P11';out.mkdir(exist_ok=True)
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=d));threading.Thread(target=sv.serve_forever,daemon=True).start()
def pcm(name):return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(d/'audio'/name),'-f','s16le','-']),dtype='<i2').astype(np.int32)
released=pcm('the-absent-bass.flac'); reconstructed=np.concatenate([pcm(f'{n}-felt.flac')+pcm(f'{n}-reed.flac') for n in range(1,4)]);delta=int(np.max(np.abs(reconstructed-released)));assert delta==0
with sync_playwright() as p:
 br=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=br.new_page(viewport={'width':360,'height':740});page.goto(f'http://127.0.0.1:{sv.server_port}/')
 page.locator('#play').click();page.wait_for_function("document.querySelector('#play').innerText.includes('暂停')");page.locator('#felt').click()
 page.locator('#play').click();state1=page.locator('#felt').get_attribute('aria-pressed')
 page.locator('nav button').first.click();state2=page.locator('#felt').get_attribute('aria-pressed')
 for i in (1,2):
  page.locator('nav button').nth(i).click();page.locator('#play').click();page.wait_for_function("document.querySelector('#play').innerText.includes('暂停')");page.locator('#play').click()
 assert state1==state2=='false';page.locator('nav button').first.click();assert page.locator('#felt').get_attribute('aria-pressed')=='false'
 assert not page.locator('#clipReference').is_visible()
 page.locator('[data-clip="3"]').click();page.wait_for_function("!document.querySelector('#stopClip').hidden")
 page.wait_for_function("document.querySelector('#stopClip').hidden",timeout=20000)
 page.locator('#shape').select_option('unsure');page.locator('#reveal').click()
 assert page.locator('#clipReference').is_visible()
 comparison=page.locator('#comparison').inner_text();page.locator('#clipReference').click()
 with page.expect_download() as dl:page.locator('#exportJournal').click()
 data=pathlib.Path(dl.value.path()).read_bytes(); journal=json.loads(data);assert journal['movements'][0]['choice']=='unsure'
 target=br.new_page(viewport={'width':1300,'height':850});target.goto(f'http://127.0.0.1:{sv.server_port}/')
 target.locator('#journalFile').set_input_files({'name':'note.json','mimeType':'application/json','buffer':data})
 target.wait_for_function("!document.querySelector('#readingResult').hidden")
 target.reload();assert target.locator('#comparison').inner_text()==comparison
 log={'comparison':comparison,'roundtrip':journal,'frame_samples':int(len(released)),'max_pcm_sum_difference':delta,'felt_before_current_tab_click':state1,'felt_after_click':state2,'all_chapters_started':True}
 print(log);(out/'root-final.json').write_text(json.dumps(log,indent=2)+'\n');br.close()
