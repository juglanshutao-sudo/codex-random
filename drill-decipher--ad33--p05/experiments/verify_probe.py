"""Replay the four V3 CLI cases in fresh directories, print the operator's view."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
cases=[
    ('plan','legacy','wide-tolerance','.02',[],'ambiguous','fully_separating'),
    ('translation','shifted','no-reference','0',[],'unverified','identical_distances'),
    ('touching','legacy','wide-tolerance','.45',['--probe-lines','7','8'],'ambiguous','overlapping_intervals'),
    ('confirmation','legacy','confirmed-after-probe','.02',[],'unique_geometry','single_geometry')
]
for label, drill, settings, tol, extra, state, probe_state in cases:
    with TemporaryDirectory() as work:
        dest=Path(work)/'result'
        args=[sys.executable,'-B',str(ROOT/'decipher.py'),str(ROOT/f'examples/{drill}.drl'),
              str(ROOT/f'examples/{settings}.json'),'--out',str(dest),'--probe-tolerance-mm',tol,*extra]
        run=subprocess.run(args,capture_output=True,text=True,check=True,cwd=work)
        print(label, flush=True)
        print(run.stdout.replace(str(dest),'result'),end='')
        result=json.loads((dest/'report.json').read_text())
        assert (result['status'],result['next_measurement']['status'])==(state,probe_state)
        baseline=ROOT/'evidence/v3'/label/'report.json'
        assert json.loads(baseline.read_text())==result
