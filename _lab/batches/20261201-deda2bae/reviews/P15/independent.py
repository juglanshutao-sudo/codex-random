from pathlib import Path
from fractions import Fraction
import csv, subprocess, sys, shutil, tempfile, json, hashlib
from PIL import Image
root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P15/8113e6167c80').glob('exposure-*'))
def run(*args,ok=True):
    result=subprocess.run([sys.executable,'-B',str(root/'shoot.py'),*map(str,args)],capture_output=True,text=True)
    assert (result.returncode==0)==ok,(args,result.stderr)
    return (result.stdout or result.stderr).strip()
def check(out):
    rows=list(csv.DictReader((out/'ledger.csv').open()))
    frames=sorted((out/'frames').glob('*.png'))
    raw=b''.join(Image.open(f).convert('RGBA').tobytes() for f in frames)
    decoded=subprocess.check_output(['ffmpeg','-v','error','-ignore_loop','1','-i',str(out/'preview.png'),'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgba','-'])
    assert raw==decoded
    assert all(hashlib.sha256(Image.open(f).tobytes()).hexdigest()==r['rgba_sha256'] for f,r in zip(frames,rows))
    print('FFmpeg matched',len(rows),'frames;',len(raw),'bytes, SHA256',hashlib.sha256(raw).hexdigest())
    return rows
with tempfile.TemporaryDirectory() as t:
    d=Path(t); shot=d/'镜头';shutil.copytree(root/'demo',shot)
    base=d/'first'
    print(run('check',shot));run('render',shot,base);a=check(base)
    print('edition bytes match', (base/'preview.png').read_bytes()==(root/'evidence/tide-signal.png').read_bytes())
    p=shot/'sheet.csv';p.write_text(p.read_text().replace('5,.,lamp1,','5,.,-,'))
    changed=d/'second';run('render',shot,changed);b=check(changed)
    print('changed frame numbers',[i+1 for i,(x,y) in enumerate(zip(a,b)) if x['rgba_sha256']!=y['rgba_sha256']])
    # Five sequential frames separate an off-origin cropped update and a repeated transparent cel.
    (shot/'shot.json').write_text(json.dumps({'version':1,'size':[3,2],'layers':['draw'],'fps':119}))
    im=Image.new('RGBA',(3,2));im.putpixel((2,1),(130,20,70,100));im.save(shot/'cels/dot.png')
    p.write_text('frame,draw,note\n1,-,\n2,dot,"one, dot"\n3,.,hold\n4,-,clear\n5,.,clear hold\n')
    corner=d/'corner';run('render',shot,corner);rows=check(corner)
    print('119 fps final endpoint',rows[-1]['end_s'],'quoted note',rows[1]['note'])
    print('off-origin pixel per frame',[Image.open(f).getpixel((2,1)) for f in sorted((corner/'frames').glob('*'))])
    print('overwrite',run('render',shot,corner,ok=False))
    p.write_text(p.read_text().replace('3,.,hold','3,missing,hold')); failed=d/'bad'
    print('bad cel',run('render',shot,failed,ok=False),'no residual export',not failed.exists())
    shutil.copyfile(root/'demo/sheet.csv',p)
    original=p.read_text().splitlines();original[7]+='"'
    p.write_text('\n'.join(original)+'\n')
    shutil.copyfile(root/'demo/shot.json',shot/'shot.json')
    print('unclosed quote in frame 7',run('check',shot,ok=False))
