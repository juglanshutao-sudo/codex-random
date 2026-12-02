"""Actual OTIO handoff with a separately decoded thumbnail, and special path cases."""
import json,sys,subprocess,shutil,hashlib
from pathlib import Path
import opentimelineio as O
from urllib.parse import unquote
work=Path(sys.argv[1]);work.mkdir();src=work/'source'; shutil.copytree('examples/night-shift',src)
def cli(*args,ok=True):
 p=subprocess.run([sys.executable,'-B','reel.py',*map(str,args)],capture_output=True,text=True)
 if ok:assert p.returncode==0,(p.stdout,p.stderr)
 else:assert p.returncode!=0
 return (p.stdout+p.stderr).strip()
P=work/'plan.json';out=work/'handoff';cli('plan',src/'edit.otio',src/'media',P)
original=O.adapters.read_from_file(str(src/'edit.otio'))
before=json.loads((src/'edit.otio').read_bytes())
print('plan statuses',[g['status'] for g in json.loads(P.read_bytes())['groups']])
print(cli('apply',P,out,'--choose','G001=CARD-B/C0001.mov','--choose','G002=CARD-A/Slate %20.mov'))
tl=O.adapters.read_from_file(str(out/'reconnected.otio'));targets=[]
for a,b in zip(original.find_clips(),tl.find_clips(),strict=True):
 assert a.name==b.name and a.source_range==b.source_range
 ref=b.media_reference
 if hasattr(ref,'target_url'):
  p=out/unquote(ref.target_url)
  if p.is_file():targets.append(p.resolve())
assert targets==[(src/'media/CARD-B/C0001.mov').resolve()]*2+[(src/'media/CARD-A/Slate %20.mov').resolve()]
def pixel(path):
 return subprocess.check_output(['ffmpeg','-v','error','-ss','1.9','-i',str(path),'-frames:v','1','-vf','scale=1:1','-f','rawvideo','-pix_fmt','rgb24','-'])
print('RGB at t=1.9s, chosen and competing cards:',list(pixel(targets[0])),list(pixel(src/'media/CARD-A/C0001.mov')))
assert pixel(targets[0])[2]>245 and pixel(src/'media/CARD-A/C0001.mov')[0]>245
ref=before['tracks']['children'][0]['children'][0]['media_references']['original']
for kind,name in [('raw','/old mount/ROLL#3.mov'),('uri','file:///old%20mount/ROLL%233.mov')]:
 d=json.loads((src/'edit.otio').read_bytes());d['tracks']['children'][0]['children']=d['tracks']['children'][0]['children'][:1]
 d['tracks']['children'][0]['children'][0]['media_references']['original']['target_url']=name
 ed=work/f'{kind}.otio';ed.write_text(json.dumps(d));O.adapters.read_from_file(str(ed))
 (src/'media'/'ROLL#3.mov').write_bytes(targets[0].read_bytes())
 pp=work/f'{kind}.json';cli('plan',ed,src/'media',pp);g=json.loads(pp.read_bytes())
 print(kind,'groups',[(r['basename'],r['status']) for r in g['groups']],'skips',[r['why'] for r in g['skipped']])
 if kind=='uri':assert g['groups'][0]['status']=='one-compatible'
print('bad choice',cli('apply',P,work/'wrong','--choose','G001=SHORT/C0001.mov',ok=False))
assert not (work/'wrong').exists()
