"""Independent acceptance checks for the frozen P10 and P11 command-line products."""
import json
import subprocess
import tempfile
import sys
from pathlib import Path
from fractions import Fraction as F
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ARCHIVES = Path('/tmp/product15-v1')
PROJ10 = next(ARCHIVES.glob('cue-ancestry*'))
PROJ11 = next(ARCHIVES.glob('divide-once*'))

def run(args,cwd,expect=0):
    print('$', ' '.join(map(str,args)),flush=True)
    c=subprocess.run(list(map(str,args)),cwd=cwd,capture_output=True,text=True)
    print((c.stdout+c.stderr).strip(),flush=True)
    assert c.returncode==expect,(c.returncode,expect)
    return c.stdout

def subtitle(t):
    def cue(*args,expect=0):
        return run([sys.executable,'-B','cue.py',*args],PROJ10,expect)
    target=t/'audio'
    cue('export',HERE/'p10-external.ttml',target)
    cue('inspect',target,'C0003')
    tr=json.loads((target/'trace.json').read_text())
    marks=[(r['start_s'],r['end_s'],r['status']) for r in tr['cues']]
    assert marks == [('9/4','11/4','exported'),('5/2','7/2','exported'),('29/8','5','exported'),('21/4','5','outside')]
    print('Expected independent rational intervals:',marks)
    raw=run(['ffprobe','-v','error','-show_entries','packet=pts_time,duration_time','-of','csv=p=0',target/'subtitles.vtt'],PROJ10).splitlines()
    assert [r.rstrip(',') for r in raw]==['2.250000,0.500000','2.500000,1.000000','3.625000,1.375000']
    cue('export',HERE/'p10-hidden.ttml',t/'hidden')
    print('Visibility counterexample from exported VTT:', (t/'hidden'/'subtitles.vtt').read_text().strip())
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(target)))
    Thread(target=server.serve_forever,daemon=True).start()
    for viewport in [(1200,800),(375,812)]:
        with sync_playwright() as p:
            with p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']) as b:
                page=b.new_page(viewport=dict(zip(('width','height'),viewport)),accept_downloads=True)
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                page.locator('#C0003 summary').click()
                text=page.locator('#C0003 pre').inner_text()
                assert '29/8s' in text and '7/2s' in text
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                with page.expect_download() as dl:
                    page.get_by_role('link',name='下载 WebVTT').click()
                assert dl.value.path().read_bytes()==(target/'subtitles.vtt').read_bytes()
                print('Chromium',viewport,'opened C0003, downloaded byte-identical VTT; predecessor path is plain text, no link:',page.locator('#C0003 pre a').count())

def division(t):
    def cli(*args,expect=0):
        return run([sys.executable,'-B','divide.py',*args],PROJ11,expect)
    quote=HERE/'p11-external.json'
    cli('solve',quote,'--out',t/'deed.json')
    cli('replay',t/'deed.json','--against',quote,'--step','1')
    d=json.loads((t/'deed.json').read_text())
    assert d['moves']==[dict(name='灯架',part='1/11',before=['60','70'],after=['700/11','700/11'])]
    assert d['final']['values']==[['700/11','400/11'],['400/11','700/11']]
    d['final']['items'][0]['shares'][0]='0'
    (t/'wrong.json').write_text(json.dumps(d))
    cli('replay',t/'wrong.json','--against',quote,expect=2)
    cli('sample',t/'nyu.json')
    cli('shift',t/'nyu.json','Bob','B','A','5','--out',t/'edited.json')
    cli('solve',t/'edited.json','--out',t/'edited-deed.json')
    cli('replay',t/'edited-deed.json','--against',t/'nyu.json',expect=2)
    cli('replay',t/'edited-deed.json','--against',t/'edited.json')
    orig=json.loads((t/'nyu.json').read_text())
    dd=json.loads((t/'edited-deed.json').read_text())
    real=sum(F(r['shares'][0])*i['points'][0] for r,i in zip(dd['final']['items'],orig['items']))
    assert real==F(517,8)
    print('Edited allocation: Bob reported value = 261/4, same allocation scored using original bids =',real)
    for fs in [PROJ11/'examples/nyu.json',PROJ11/'examples/retirement.json']:
        cli('solve',fs)

with tempfile.TemporaryDirectory() as scratch:
    {'p10':subtitle,'p11':division}[sys.argv[1]](Path(scratch))
