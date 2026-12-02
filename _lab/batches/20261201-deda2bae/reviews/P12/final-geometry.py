from pathlib import Path
import sys
import numpy as np
from PIL import Image

root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else next(Path('/workspace/intake-deda/snapshots/P12/c05508111d79').glob('catacaustic-*'))
sys.path.insert(0,str(root))
from optics import first_hit_distances

# Oblique inward launches at sampled vertices of an ellipse. For p on the
# ellipse solve sum((p+t*d)^2/axes^2)=1 after dividing by the known root t=0.
axes=np.array([1.7,.58])
tips=np.linspace(0,2*np.pi,129)[:-1]
p=axes*np.column_stack([np.cos(tips),np.sin(tips)])
rot=.29
direction=-p@np.array([[np.cos(rot),np.sin(rot)],[-np.sin(rot),np.cos(rot)]])
direction/=np.linalg.norm(direction,axis=1)[:,None]
target=-2*np.sum(p*direction/axes**2,axis=1)/np.sum(direction**2/axes**2,axis=1)
for segments in (256,512,1024):
    t=np.linspace(0,2*np.pi,segments+1); poly=axes*np.column_stack([np.cos(t),np.sin(t)])
    result=first_hit_distances(p,direction,poly,5)
    error=float(abs(result-target).max())
    print('independent ellipse',segments,'edges, 128 rays, max absolute chord error',error)
    assert error<.001
assert error<.00006
# Two positive crossings at distances 1, 3. Reversing vertex order preserves first.
zig=np.array([[1.,-1.],[1.,1.],[3.,1.],[3.,-1.]])
for v in (zig,zig[::-1]):
    answer=first_hit_distances(np.array([[0.,0.]]),np.array([[1.,0.]]),v,9)[0]
    assert answer==1
print('multiple crossings, reversed vertex order: nearest = 1 in both cases')
import tempfile, subprocess, json
with tempfile.TemporaryDirectory() as temp:
    folder=Path(temp); r=json.loads((root/'recipes/01-perihelion.json').read_text())
    r['title']='THE WANDERING MIRROR'
    spec=folder/'long.json';spec.write_text(json.dumps(r))
    for w in (240,960):
        dest=folder/'title.png'
        subprocess.run([sys.executable,'-B',str(root/'folio.py'),str(spec),str(dest),'--width',str(w)],check=True)
        im=np.asarray(Image.open(dest))
        region=im[round(.976*w):round(1.064*w)]
        ys,xs=np.where(region[:,:,0]<100)
        print('V1 long title at width',w,'ink range',min(xs),max(xs),'right margin',w-1-max(xs))
        assert min(xs)>0 and max(xs)<w-2
    for recipe in sorted((root/'recipes').glob('*.json')):
        target=folder/recipe.with_suffix('.png').name
        subprocess.run([sys.executable,'-B',str(root/'folio.py'),str(recipe),str(target)],check=True)
        assert target.read_bytes()==(root/'editions'/target.name).read_bytes()
        print('shipped edition byte-exact',target.name)
    target=folder/'02-suture.webp'
    subprocess.run([sys.executable,'-B',str(root/'folio.py'),str(root/'recipes/02-suture.json'),str(target),'--width','460','--frames','48','--fps','12'],check=True)
    assert target.read_bytes()==(root/'editions'/target.name).read_bytes()
    with Image.open(target) as animated:
        durations=[]
        for i in range(animated.n_frames):
            animated.seek(i); animated.load(); durations.append(animated.info['duration'])
        print('animated edition byte-exact',len(durations),'frames',sum(durations),'ms; loops tag',animated.info['loop'])
