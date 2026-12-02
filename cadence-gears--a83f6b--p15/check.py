"""Exercise failure cases through the public command line. Run from any directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from benchmark import BASE,cli,read
from cadence import OUTPUT

def rejected(*args):
    p = subprocess.run([sys.executable,str(BASE/'cadence.py'),*map(str,args)],capture_output=True,text=True)
    assert p.returncode != 0 and 'cadence:' in p.stderr and 'Traceback' not in p.stderr, p.stderr
    print(p.stderr.strip().split(': ',1)[-1].replace(str(tmp),'<tmp>'))

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    src = tmp/'ride.csv'
    dest = tmp/'out.csv'
    model = BASE/'examples/model.json'
    for body in ('0,15,70\n0,20,80','0,nan,45','0,2,-1','0,9'):
        src.write_text('time_s,speed_kmh,cadence_rpm\n'+body)
        dest.write_text('untouched')
        rejected('infer',model,src,dest)
        assert dest.read_text()=='untouched'
    src.write_text('time_s,speed_kmh,cadence_rpm\n0,18,60\n')
    rejected('fit',src,tmp/'fit.json','--bands',2)
    rejected('infer',model,src,src)
    src.write_text('time_s,speed_kmh,cadence_rpm\n'+'\n'.join(f'{i},18,60' for i in range(18)))
    rejected('fit',src,tmp/'fit.json','--bands',2)
    cli('fit',src,tmp/'fit.json','--bands',1)
    rejected('label',model,'G9','test',tmp/'labeled.json')
    broken=json.loads(model.read_text())
    broken['bands'][0]['sd_log']=0
    bad=tmp/'bad.json'
    bad.write_text(json.dumps(broken))
    rejected('infer',bad,src,dest)
    samples = [(t,0 if t < 2 else 18,0) for t in range(12)]
    src.write_text('time_s,speed_kmh,cadence_rpm\n'+'\n'.join(','.join(map(str,r)) for r in samples))
    cli('infer',model,src,dest)
    assert {r['state'] for r in read(dest)} == {'stopped','coasting'}
    assert all(not r['shift_from'] and not r['band'] for r in read(dest))
    # Initially G1 for three seconds, then gap, then G2. The shift time is unknown.
    src.write_text('time_s,speed_kmh,cadence_rpm\n0,14.64,80\n1,14.64,80\n2,14.64,80\n10,20.16,80\n11,20.16,80\n12,20.16,80')
    cli('infer',model,src,dest)
    assert [r['band'] for r in read(dest)]==['G1']*3+['G2']*3
    assert not any(r['shift_from'] for r in read(dest))
    print('single-band fit, sparse/indistinct data, nonpedaling and gap behavior verified')
