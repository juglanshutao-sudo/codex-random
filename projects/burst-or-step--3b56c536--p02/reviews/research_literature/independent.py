"""Run from the frozen P02 project directory. Exercise the normal public CLI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess, sys
p = json.loads(Path('protocol.json').read_text())
with TemporaryDirectory() as t:
    f = Path(t)/'record.json'
    for penalty in [3.375, 4, 5]:
        print('penalty',penalty,'cap',2.25)
        for d in [1,2,3,4,5]:
            f.write_text(json.dumps({'samples':[0]*8+[5]*d+[0]*8+[2]*8,'levels':[0,2,5],'penalty':penalty,'cap':2.25,'min_length':1}))
            got = subprocess.run([sys.executable,'-B','burst.py','fit',str(f)],check=True,capture_output=True,text=True)
            out = json.loads(got.stdout)
            cuts = out['capped']['cuts']
            expected = [8,8+d,16+d] if d*2.25 > 2*penalty else [16+d]
            assert cuts == expected, (penalty,d,cuts,expected)
            print(' duration',d,'squared',out['squared']['cuts'],'capped',cuts)
    # Expose a disagreement between the protocol narrative and the tolerance actually used.
    ctl = {**p,'match_tolerance':0,'seed_count':2}
    f.write_text(json.dumps(ctl))
    dst=Path(t)/'trial'
    subprocess.run([sys.executable,'-B','burst.py','study',str(dst),'--protocol',str(f)],capture_output=True,check=True)
    saved=json.loads((dst/'protocol.json').read_text())
    print('custom protocol tolerance:',saved['match_tolerance'],'retained description:',saved['event_rule'])
