import itertools,json,math,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
import tempfile
root=Path(tempfile.mkdtemp()); project=Path(sys.argv[1]).resolve()
for which in ('undercut','overcut'):
 design=json.loads((project/'examples'/f'{which}.json').read_text())
 output=root/(which+'-oracle')
 subprocess.run([sys.executable,project/'facet.py','proof',project/'examples'/f'{which}.json',output],check=True)
 ledger=json.loads((output/'ledger.json').read_text())
 half=[]
 for axis in range(3):
  for sign in (1,-1):
   n=np.eye(3)[axis]*sign
   half.append((*n,design['blank_mm'][axis]/2))
 constraints=[]
 for tier in design['tiers']:
  for index in tier['indices']:
   t=math.radians(tier['angle_deg']); a=2*math.pi*index/design['gear']; s=1 if tier['side']=='crown' else -1
   n=np.array([s*math.sin(t)*math.sin(a),math.sin(t)*math.cos(a),s*math.cos(t)])
   d=tier['offset_mm'] if 'offset_mm' in tier else np.sum(abs(n)*design['blank_mm'])/2-tier['depth_mm']
   constraints.append((*n,d))
 volerr=pterr=0; meetcount=0
 for row,plane in zip(ledger['steps'],constraints):
  half.append(plane); H=np.array(half); N=H[:,:3]; b=H[:,3]
  combos=np.array(list(itertools.combinations(range(len(b)),3)))
  triples=N[combos]; offsets=b[combos]; keep=np.abs(np.linalg.det(triples))>1e-10
  answers=np.linalg.solve(triples[keep],offsets[keep,:,None])[:,:,0]
  pts=answers[np.all(answers@N.T<=b[None,:]+1e-8,axis=1)]
  pts=np.unique(np.round(pts,11),axis=0)
  volume=ConvexHull(pts).volume
  got=np.array([m['xyz_mm'] for m in row['meetpoints']]); assert len(got)==len(pts)
  meetcount+=len(pts)
  pairwise=np.linalg.norm(got[:,None]-pts[None,:],axis=2)
  pterr=max(pterr,np.max(pairwise.min(axis=0)),np.max(pairwise.min(axis=1)))
  volerr=max(volerr,abs(volume-row['volume_mm3']))
 print(which,'meet rows:',meetcount,'max xyz distance:',pterr,'max volume error:',volerr,'final:',volume)
