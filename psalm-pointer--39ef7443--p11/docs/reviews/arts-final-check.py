"""Independent public-entry and PCM checks. Run from the Psalm Pointer project root."""
import csv,hashlib,json,re,shutil,subprocess,tempfile,wave
from pathlib import Path
import numpy as np

def ctl(*args,rc=0):
 proc=subprocess.run(['python','pointer.py',*map(str,args)],capture_output=True,text=True)
 assert proc.returncode==rc,(args,proc.returncode,proc.stderr)
 return (proc.stderr if rc else proc.stdout).strip()

def data(path): return json.loads(path.read_text())

def frames(path):
 with wave.open(str(path)) as f:
  assert f.getnchannels()==1 and f.getsampwidth()==2 and f.getframerate()==16000
  return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')

with tempfile.TemporaryDirectory() as d:
 base=Path(d);parent=base/'parent'; child=base/'child'; other=base/'other'
 pick=ctl('point','examples/fork.json','--pick','1,2','--out',parent)
 assert 'selected termination 2/3   #4 still' in pick
 print(pick)
 print(ctl('revise',parent,'--half','termination','--accents',5,'--reason','Close the held light on two notes.','--out',child))
 print(ctl('verify',child,'--parent',parent))
 a,b=[data(p/'underlay.json') for p in (parent,child)]
 assert a['underlay']['mediant']==b['underlay']['mediant']
 assert b['revisions'][-1]['parent_ledger_sha256']==hashlib.sha256((parent/'underlay.json').read_bytes()).hexdigest()
 ctl('point','examples/fork.json','--pick','1,1','--out',other)
 print('other parent',ctl('verify',child,'--parent',other,rc=2))
 for file in ('practice.wav','score.svg'):
  broken=base/file.replace('.','-');shutil.copytree(child,broken)
  (broken/file).unlink()
  print('missing',file,ctl('verify',broken,rc=2))
  raw=(parent/file).read_bytes();(broken/file).write_bytes(raw)
  print('mixed',file,ctl('verify',broken,rc=2))
  manifest=data(broken/'manifest.json');manifest[file]=hashlib.sha256(raw).hexdigest()
  (broken/'manifest.json').write_text(json.dumps(manifest))
  print('mixed + updated digest',file,ctl('verify',broken,rc=2))
 drill=base/'drill';control=base/'control'
 ctl('drill',child,'--half','termination','--repeat',3,'--speed',125,'--transpose',7,'--echo','--out',drill)
 ctl('drill',child,'--half','termination','--repeat',1,'--out',control)
 n=frames(drill/'drill.wav');nr=frames(control/'drill.wav')
 with (drill/'cues.tsv').open() as f: cues=list(csv.DictReader(f,delimiter='\t'))
 part=(child/'score.gabc').read_text().split('(;)')[1]
 pitches=[p for notes in re.findall(r'\(([a-m]+)\)',part) for p in notes]
 ref={p:523.2511306*2**((i+7)/12) for p,i in zip('abcdefghijklm',[-15,-13,-12,-10,-8,-7,-5,-3,-1,0,2,4,5])}
 errs=[];windows=[]
 for turn in range(1,4):
  events=[e for e in cues if int(e['cycle'])==turn]
  assert [e['gabc'] for e in events if e['event']=='note']==pitches
  for e in events:
   s,t=int(e['start_frame']),int(e['end_frame'])
   assert 0<=s<t<=len(n) and abs(float(e['start_s'])-s/16000)<1e-5
   if e['event']=='note':
    length=t-s; central=n[s+length//5:t-length//5]
    spec=abs(np.fft.rfft(central*np.hanning(len(central)),n=65536))
    f0=16000*np.argmax(spec)/65536
    errs.append(abs(1200*np.log2(f0/ref[e['gabc']])))
   else:
    assert not np.any(n[s:t])
    if e['event']=='sing_alone':
     phrase=int(next(z for z in events if z['event']=='breath')['start_frame'])-int(events[0]['start_frame'])
     assert t-s==phrase;windows.append(phrase)
 assert int(cues[-1]['end_frame'])==len(n)
 assert max(errs)<2 and len(errs)==18
 print('pitches per call',''.join(pitches),'calls',len(windows),'notes',len(errs),'max cents',round(max(errs),4))
 print('solo windows, silent frames',windows,'full drill frames',len(n),'straight 100% control frames',len(nr))
 assert all(abs(w-0.8*len(nr))<8 for w in windows)
