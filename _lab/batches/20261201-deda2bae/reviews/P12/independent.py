from pathlib import Path
import json, subprocess, sys, tempfile, io
from PIL import Image, ImageFont
from playwright.sync_api import sync_playwright
import numpy as np

root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P12/fd6820d91ae7').glob('catacaustic-*'))
def call(*args, status=0):
    r=subprocess.run([sys.executable,'-B','folio.py',*map(str,args)], cwd=root,capture_output=True,text=True)
    assert r.returncode==status,(args,r.stderr)
    return r.stderr.strip()

def data(path):
    with Image.open(path) as im:
        return np.array(im.convert('RGB')).astype('int16')

with tempfile.TemporaryDirectory() as temp:
    d=Path(temp); recipe=d/'custom.json'
    for f in sorted((root/'recipes').glob('*.json')):
        p=d/f.with_suffix('.png').name
        call(f,p)
        print(p.name,'exact edition',p.read_bytes()==(root/'editions'/p.name).read_bytes())
    anim=d/'02-suture.webp'; call(root/'recipes/02-suture.json',anim,'--width',460,'--fps',12,'--frames',48)
    print('webp byte-exact',anim.read_bytes()==(root/'editions'/anim.name).read_bytes())
    frames=[]; lengths=[]
    with Image.open(anim) as im:
        loop=im.info['loop']
        for i in range(im.n_frames):
            im.seek(i); im.load()
            lengths.append(im.info['duration'])
            frames.append(np.asarray(im.convert('RGB').resize((96,112)),dtype=float))
    print('decoded frame durations ms',len(lengths),set(lengths),'total',sum(lengths),'loop tag',loop)
    print('per-frame pixel change at seam and median',
          round(abs(frames[-1]-frames[0]).mean(),2),
          round(np.median([abs(a-b).mean() for a,b in zip(frames,frames[1:])]),2))
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium')
        page=b.new_page(viewport={'width':500,'height':580})
        import base64
        page.set_content('<img src="data:image/webp;base64,'+base64.b64encode(anim.read_bytes()).decode()+'">'); page.wait_for_selector('img')
        first=page.locator('img').screenshot(); page.wait_for_timeout(800)
        second=page.locator('img').screenshot()
        print('Chromium version',b.version,'playback screen changed',first!=second)
        b.close()
    r=json.loads((root/'recipes/01-perihelion.json').read_text())
    baseline=data(d/'01-perihelion.png')[57:892]
    r['mirror']['modes']=[[2,.14,30]]
    recipe.write_text(json.dumps(r)); call(recipe,d/'effect.png')
    modes=data(d/'effect.png')[57:892]
    r['source']['angle']+=12
    recipe.write_text(json.dumps(r)); call(recipe,d/'effect.png')
    changed=data(d/'effect.png')[57:892]
    print('image-panel mean RGB delta, mirror only / angle only',round(abs(baseline-modes).mean(),2),round(abs(changed-modes).mean(),2))
    r['title']='THE WANDERING MIRROR'
    recipe.write_text(json.dumps(r)); call(recipe,d/'long.png')
    a=data(d/'long.png');font=ImageFont.truetype('DejaVuSerif.ttf',70)
    print('accepted 20-letter title; typeset endpoint',32+font.getlength(r['title']),'sheet width',a.shape[1], 'ink pixels in last title column', (a[939:1026,-1,0]<150).sum())
    prev=(d/'effect.png').read_bytes(); r['mirror']['aperture']=[0,0]; recipe.write_text(json.dumps(r))
    print('bad aperture error',call(recipe,d/'effect.png',status=2),'prior output intact',prev==(d/'effect.png').read_bytes())
