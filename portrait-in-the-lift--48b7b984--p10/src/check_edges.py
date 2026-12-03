#!/usr/bin/python3
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess as sp
import sys

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory(dir=root) as temp:
    work=Path(temp)
    edit=json.loads((root/'edit.json').read_text())
    second=next(i for i,shot in enumerate(edit) if shot['id']=='nod-b')
    altered=sum(shot['frames'] for shot in edit[:second])+7
    edit[2]['frames']=31
    (work/'bad.json').write_text(json.dumps(edit))
    proc=sp.run([sys.executable,str(root/'src/render.py'),'--out',str(work/'bad-out'),'--edit',str(work/'bad.json')],capture_output=True,text=True)
    print('shortened second-long exposure:',proc.returncode,proc.stderr.strip())
    assert proc.returncode==2 and not (work/'bad-out/film').exists()
    proc=sp.run([sys.executable,str(root/'src/verify.py'),str(work/'absent.mp4')],capture_output=True,text=True)
    print('missing movie:',proc.returncode)
    assert proc.returncode==2
    tamper=work/'one-frame.mkv'
    sp.run(['ffmpeg','-v','error','-i',str(root/'film/three-nods.mp4'),'-vf',f"drawbox=x=10:y=10:w=9:h=9:color=white:t=fill:enable='eq(n,{altered})'",'-c:v','ffv1','-threads','2','-c:a','copy',str(tamper)],check=True)
    proc=sp.run([sys.executable,str(root/'src/verify.py'),str(tamper)],capture_output=True,text=True)
    report=json.loads(proc.stdout)
    print('modified presentation frame',altered,proc.returncode,'local discrepancies',report['mismatch_local_frames'])
    assert proc.returncode==1 and report['mismatch_local_frames']==[7]
