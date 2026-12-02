import sys,subprocess,json
from pathlib import Path
root=Path(sys.argv[1]); dest=root/'handoff'
def verify(ok):
 p=subprocess.run([sys.executable,'-B','reel.py','verify',str(dest)],capture_output=True,text=True)
 assert (p.returncode==0)==ok,(p.stdout,p.stderr); print(p.returncode,(p.stdout+p.stderr).strip())
(root/'plan.json').rename(root/'away.plan');(root/'source/edit.otio').rename(root/'source/away.edit')
verify(True)
media=root/'source/media/CARD-B/C0001.mov';original=media.read_bytes();media.write_bytes(original+b'changed');verify(False);media.write_bytes(original)
receipt=dest/'receipt.json';saved=receipt.read_bytes();d=json.loads(saved);d['decisions'][0]['uses'][0]['location']=d['decisions'][1]['uses'][0]['location'];receipt.write_text(json.dumps(d));verify(False);receipt.write_bytes(saved)
tl=dest/'reconnected.otio';original=tl.read_bytes();tl.write_bytes(original+b'\n');verify(False);tl.write_bytes(original);verify(True)
