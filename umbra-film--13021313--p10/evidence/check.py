"""Boundary checks for editing and deterministic frame recreation. Run from any directory."""
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render import ROOT, read_score, frame

base=json.loads((ROOT/'score.json').read_text())
with tempfile.TemporaryDirectory() as scratch:
    file=Path(scratch)/'example.json'
    for label,key,val in [('split frame','seconds',2.123),('overtravel','truck',130),('past end','calls',[100]),('bad id','id','missing'),('invalid pitch','notes',[[1,-2]])]:
        s=copy.deepcopy(base)
        s['shots'][0][key]=val
        file.write_text(json.dumps(s))
        try: read_score(file)
        except ValueError: print('rejected',label)
        else: raise AssertionError(label)
    file.write_text(json.dumps(base))
    shots=read_score(file)['shots']
    for shot in shots:
        a=frame(shot,.1).tobytes()
        assert a==frame(shot,.1).tobytes()
        assert a!=frame(shot,shot['seconds']*.7).tobytes()
        print(shot['id'],'repeatable, moves')
