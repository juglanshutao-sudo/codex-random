"""Independent lane optimum, digital page geometry and isolated note spectral checks."""
import json,random,sys,itertools,subprocess,wave
from pathlib import Path
import numpy as np
import pymupdf
sys.path.insert(0,str(Path.cwd()))
from score import fresh, arrange, ScoreError
work=Path(sys.argv[1]);work.mkdir(parents=True,exist_ok=True)
rng=random.Random(17177); impossible=0; ok=0
for rep in range(300):
 p=fresh('短句');p['machine']['gap_mm']=rng.choice([4,5,6]); gap=(p['machine']['gap_mm']+1)//2
 n=sorted([rng.randrange(12) for _ in range(5)])
 notes=p['notes']=[dict(id=f'n{i}',pitch='C4',tick=t,window=rng.randrange(3),locked=rng.random()<.23) for i,t in enumerate(n)]
 choices=[[event['tick']] if event['locked'] else [None,*range(max(0,event['tick']-event['window']),event['tick']+event['window']+1)] for event in notes]
 best=None
 for choice in itertools.product(*choices):
  kept=[t for t in choice if t is not None]
  if any(b-a<gap for a,b in zip(kept,kept[1:])):continue
  cost=(-len(kept),sum((a-b)**2 for a,b in zip(n,choice) if b is not None))
  if best is None or cost<best:best=cost
 try:rows=arrange(p)
 except ScoreError:
  assert best is None;impossible+=1;continue
 score=(-sum(row['final_tick'] is not None for row in rows),sum((r['delta_tick'] or 0)**2 for r in rows))
 assert best==score;ok+=1
print('optimum',ok,'impossible locks',impossible)
def call(*cmd):
 return subprocess.check_output([sys.executable,'-B','stripwright.py',*map(str,cmd)],text=True)
csv=work/'own.csv'; csv.write_text('id,pitch,tick,window,locked,omit\nstart,C4,0,0,true,false\nmute,D5,8,0,false,true\nend,C6,104,0,true,false\n')
proj=work/'own.json';call('import-csv',csv,proj)
rev=work/'changed.json';call('edit',proj,'end',rev,'--tick',106)
out=work/'own-out'; print('render',call('render',rev,out).strip())
with pymupdf.open(out/'pages.pdf') as doc:
 mm=72/25.4
 assert np.allclose([doc[0].rect.width/mm,doc[0].rect.height/mm],[210,297],atol=.001)
 holes=[]; scales=[]
 for g in doc[0].get_drawings():
  box=g['rect'];ops=[i[0] for i in g['items']]
  if ops==['c']*4:holes.append(((box.x0+box.x1)/2/mm,(box.y0+box.y1)/2/mm))
  if ops==['l'] and abs(box.width/mm-50)<.001:scales.append(box.width/mm)
 print('page',doc.page_count,'hole centres mm',holes,'scale mm',scales)
 assert np.allclose(holes,[(26,48.5),(48,136.5)],atol=.001) and len(scales)==1
 doc[0].get_pixmap().save(work/'own-page.png')
with pymupdf.open(out/'calibration.pdf') as doc:doc[0].get_pixmap().save(work/'own-calibration.png')
for n in ['source','arranged']:
 with wave.open(str(out/(n+'.wav'))) as wav:
  fs=wav.getframerate();x=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2')
 def peak(t):
  seg=x[round(t*fs):round(t*fs)+2048]
  if not np.any(seg):return 0
  return np.argmax(abs(np.fft.rfft(seg*np.hanning(len(seg)))))*fs/len(seg)
 hz=[peak(t*60/(96*4)) for t in (0,8,106)]
 print(n,len(x),fs,'Hz',hz)
 assert abs(hz[0]-261.626)<4 and abs(hz[2]-1046.5)<4 and (abs(hz[1]-587.33)<4 if n=='source' else hz[1]==0)
