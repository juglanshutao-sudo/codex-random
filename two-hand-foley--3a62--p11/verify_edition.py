"""Verify shipped editions and the edited-score regressions from the project directory."""
import argparse
import importlib.util
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import fitz
from shutil import which
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--player", type=Path, help="optional path to the batch audio_playback.py helper")
args = parser.parse_args()
p=Path.cwd()
sys.path.insert(0,str(p))
from test_foley import read
from planner import solve
def run(args,expect=0):
    res=subprocess.run(args,capture_output=True,text=True)
    assert res.returncode==expect,(res.returncode,res.stdout[-200:],res.stderr)
    return res
def hashfile(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='p11-3a62-final-') as tmp:
    tmp=Path(tmp)
    for name in ['night','seated']:
        valid=tmp/name
        run([sys.executable,'foley.py',f'scores/{name}.json','--out',str(valid)])
        if name=='night':
            # Every published file is an identical match on a full fresh export.
            for f in valid.iterdir():
                assert hashfile(f)==hashfile(Path('demo')/f.name),f
        else:
            assert hashfile(valid/'score.pdf')==hashfile(Path('demo/seated-score.pdf'))
            assert hashfile(valid/'schedule.csv')==hashfile(Path('demo/seated.csv'))
            a=run(['ffmpeg','-v','error','-i',str(valid/'rehearsal.wav'),'-f','hash','-']).stdout
            b=run(['ffmpeg','-v','error','-i','demo/seated.flac','-f','hash','-']).stdout
            assert a==b
    old=tmp/'old'; old.mkdir(); (old/'rehearsal.wav').write_bytes(b'prior take'); (old/'score.pdf').mkdir()
    err=run([sys.executable,'foley.py','scores/night.json','--out',str(old)],1)
    assert (old/'rehearsal.wav').read_bytes()==b'prior take'
    printed=read('night'); printed['cues'][3]['strokes']=[i*33 for i in range(44)]
    for t in (54000,55000,59000): printed['sections'].append(dict(name=f'Late cue {t}',direction=f'Turn the paper {t}',start=t))
    mod=tmp/'44-strokes.json'; mod.write_text(json.dumps(printed))
    run([sys.executable,'foley.py',str(mod),'--out',str(tmp/'long')])
    rendered=(tmp/'long'/'score.pdf')
    pdftext=' '.join(run(['pdftotext','-layout',str(rendered),'-']).stdout.split())
    assert '1.419' in pdftext and 'Late cue 59000' in pdftext and 'Turn the paper 59000' in pdftext
    with fitz.open(rendered) as d:
        late_pages=len(d)
    edit=read('seated'); edit['cues'][9]['target']=31250
    assert next(r['hit'] for r in solve(edit)['schedule'] if r['id']=='10')==31250
    results={'replay_bytes':{f.name:hashfile(f) for f in sorted((tmp/'night').iterdir())},
             'seated_decoded_pcm':a.strip(),'long_regression':{'strokes':44,'last_offset':'1.419','last_section':'Turn the paper 59000','pages':late_pages},
             'refused_export_exit':err.returncode,'existing_audio_after_refusal':(old/'rehearsal.wav').read_text(),'edited_bell_ms':31250}
if args.player:
    from playwright.sync_api import sync_playwright
    spec=importlib.util.spec_from_file_location('checker',args.player); checker=importlib.util.module_from_spec(spec); spec.loader.exec_module(checker)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('chromium'),headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        results['chromium_version']=browser.version
        results['playback']=[checker.check(browser,p/'demo'/filename,mime) for filename,mime in [('rehearsal.wav','audio/wav'),('seated.flac','audio/flac')]]
        browser.close()
print(json.dumps(results,indent=2))
