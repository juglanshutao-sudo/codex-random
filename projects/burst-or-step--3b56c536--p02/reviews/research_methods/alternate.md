# Alternate calibration check

```sh
python3 -B - <<'PY'
import json,sys,subprocess,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    top=Path(tmp); f=top/'protocol.json'
    p=json.loads(Path('protocol.json').read_text());tiny=1e-10
    p.update(step_levels=[0,2*tiny],levels=[0,2*tiny,3*tiny,5*tiny],pulse_levels=[3*tiny,5*tiny],noise_sd=0,penalty=4*tiny*tiny,cap=2.25*tiny*tiny,seed_count=2)
    f.write_text(json.dumps(p))
    run=subprocess.run([sys.executable,'-B','burst.py','study',str(top/'out'),'--protocol',str(f)],text=True,capture_output=True)
    print('CLI exit',run.returncode)
    print('interval after step consists of',set(json.loads((top/'out/sample.json').read_text())['samples'][36:]))
    print('one-sample metrics',json.loads((top/'out/summary.json').read_text())['one_sample'])
PY
```
