import csv,hashlib,json
from pathlib import Path
from PIL import Image
p=Path('docs/reviews/research-b-v1-evidence');a=Image.open('evidence/motion.gif');b=Image.open(p/'replayed.gif');assert a.n_frames==b.n_frames==90;unique=set();duration=0
for i in range(a.n_frames):
 a.seek(i);b.seek(i);x=a.convert('RGB').tobytes();y=b.convert('RGB').tobytes();assert x==y;assert a.info.get('duration')==b.info.get('duration');duration+=b.info['duration'];unique.add(hashlib.sha256(y).hexdigest())
assert len(unique)==90
b.seek(b.n_frames-1);b.convert('RGB').save(p/'replayed-final.png')
rows=list(csv.DictReader((p/'newton-output/trajectory.csv').open()));assert len(rows)==1 and float(rows[0]['time'])==0;assert len(list(csv.DictReader((p/'tangent-output/trajectory.csv').open())))==0
print(json.dumps({'decoded_frames':b.n_frames,'unique_frames':len(unique),'duration_ms':duration,'all_pixels_equal_committed_gif':True,'newton_failure_kept_initial_row':True,'exact_tangency_has_no_manufactured_rows':True}))
