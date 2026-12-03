"""Run in the repository root with P13 or P14. Requires NumPy and SciPy for P13."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

slot=sys.argv[1]
proj=next(Path.cwd().glob('*--1369b9aa2b--'+slot.lower()))
rev=Path.cwd()/'_lab/batches/20261202-1369b9aa2b/reviews'/slot
log={}
def cli(label,*args,data=None,rc=0):
    r=subprocess.run([sys.executable,'-B',*map(str,args)],cwd=proj,input=data,text=True,capture_output=True)
    log[label]={'args':list(map(str,args)),'code':r.returncode,'out':r.stdout,'err':r.stderr}
    assert r.returncode==rc,(label,r.stderr,r.stdout)
    return r.stdout

with tempfile.TemporaryDirectory() as tmp:
    td=Path(tmp)
    if slot=='P13':
        import numpy as np
        from scipy.spatial.transform import Rotation
        cli('tests','test_rotor.py')
        cfg=json.loads((proj/'examples/fixture.json').read_text())
        output=json.loads(cli('fixture','rotor.py','examples/fixture.json','--json','--leave-one-out'))
        obs=cfg['observations']
        def unit(v):
            a=np.array(v);return a/np.linalg.norm(a)
        predicted=[]
        for j,obsj in enumerate(obs):
            others=[r for i,r in enumerate(obs) if i!=j]
            rot,unused=Rotation.align_vectors([unit(r['measured']) for r in others],[unit(r['reference']) for r in others],weights=[r['weight'] for r in others])
            a=rot.apply(unit(obsj['reference']));b=unit(obsj['measured'])
            angle=math.degrees(math.atan2(np.linalg.norm(np.cross(a,b)),a@b))
            predicted.append(angle)
        assert np.allclose(predicted,[r['held_out_angle_deg'] for r in output['leave_one_out']],atol=1e-10,rtol=0)
        log['independent_scipy_refits']=predicted
        dup='{"observations":[{"id":"x","reference":[1,0,0],"measured":[0,1,0],"measured":[1,0,0]}]}'
        cli('repeated_key','rotor.py','-',data=dup,rc=2)
        print(cli('single','rotor.py','-','--leave-one-out',data=json.dumps({'observations':obs[:1]})).splitlines()[-1])
    elif slot=='P14':
        cli('tests','-m','unittest','-v')
        model={'bits':2,'alphabet':[['A',3],['B',1]]}
        m=td/'m';msg=td/'s';raw=td/'bare';bound=td/'bound';m.write_text(json.dumps(model));msg.write_text(json.dumps(list('ABBAAAB')))
        cli('bare','packets.py','encode',m,msg,raw);assert raw.read_bytes().hex()=='00000007b3'
        cli('wire','packets.py','encode','--bound',m,msg,bound)
        protocol=b'PhrasePackets/model/1\0'+bytes([2,2])
        for token,weight in [(b'A',3),(b'B',1)]:protocol+=len(token).to_bytes(4,'big')+token+weight.to_bytes(2,'big')
        expected=b'\xb1'+hashlib.sha256(protocol).digest()[:8]+raw.read_bytes()
        assert bound.read_bytes()==expected
        assert json.loads(cli('read','packets.py','decode','--bound',m,bound))==list('ABBAAAB')
        clone=td/'copy';os.link(msg,clone);original=msg.read_bytes()
        cli('alias','packets.py','encode',m,msg,clone,rc=2);assert msg.read_bytes()==original
        for n in range(len(expected)):
            bad=td/'truncated';bad.write_bytes(expected[:n]);cli('cut_'+str(n),'packets.py','decode','--bound',m,bad,rc=2)
        model['alphabet'].reverse();m.write_text(json.dumps(model))
        cli('mismatch','packets.py','decode','--bound',m,bound,rc=2)
        log['wire_hex']=expected.hex()
    else:raise ValueError(slot)
(rev/'root-final.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
