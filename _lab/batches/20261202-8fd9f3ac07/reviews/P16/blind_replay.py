"""Build independent stripe-free dot artwork with three known periods, then recover it."""
import random, subprocess, json, sys, tempfile
from pathlib import Path
from PIL import Image

with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    w,h=240,99
    rng=random.Random(275112)
    data=[]
    periods=(17,23,31)
    for y in range(h):
        s=periods[y//33]
        texture=[rng.choice((12,54,96,138,180,222)) for _ in range(s)]
        data.extend(texture[x%s] for x in range(w))
    im=Image.frombytes('L',(w,h),bytes(data))
    inp=p/'standalone.png'; im.save(inp)
    out=p/'blind'
    subprocess.run([sys.executable,'-B','stereofold.py','reveal',inp,out,'--near-px','15','--far-px','33'],check=True,capture_output=True)
    disp=Image.open(out/'shifts.png')
    visible=Image.open(out/'recovered.png').getchannel('A')
    by={}
    for i,s in enumerate(periods):
        correct=wrong=missing=0
        for y in range(i*33+7,(i+1)*33-7,3):
            for x in range(22,w-22,3):
                v=disp.getpixel((x,y))
                assert bool(v)==bool(visible.getpixel((x,y)))
                correct+=v==s
                wrong+=bool(v and v!=s)
                missing+=v==0
        assert correct>400 and wrong==0
        by[s]=(correct,wrong,missing)
    print('lag:(exact,wrong,missing); interior sampled regions',by)
    # Opaque RGBA is preserved. A single almost-opaque pixel must be surfaced.
    bundle=Path('examples/fathom-steps')
    im=Image.open(bundle/'art.png').convert('RGBA')
    for alpha in [255,254]:
        im.putpixel((6,11),(*im.getpixel((6,11))[:3],alpha))
        im.save(p/'review.png')
        r=subprocess.run([sys.executable,'-B','stereofold.py','verify',bundle,'--art',p/'review.png'],capture_output=True)
        ans=json.loads(r.stdout)
        print('one pixel alpha',alpha,'exit',r.returncode,'status',ans['status'])
        assert r.returncode==(0 if alpha==255 else 1)
