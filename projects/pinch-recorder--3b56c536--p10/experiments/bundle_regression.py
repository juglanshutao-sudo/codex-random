"""Independent rerun of a file/directory collision during a new proof generation."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as t:
    out=Path(t)
    args=[sys.executable,'-B',str(root/'pinch.py'),str(root/'examples/graphite-pulse.wav'),'--out',str(out)]
    subprocess.run(args,check=True,capture_output=True)
    before={name:(out/name).read_bytes() for name in ('proof.svg','sectors.csv')}
    (out/'report.json').unlink()
    (out/'report.json').mkdir()
    result=subprocess.run(args+['--fixed','110'],text=True,capture_output=True)
    observed={name:(out/name).read_bytes()==value for name,value in before.items()}
    print(json.dumps({'exit':result.returncode,'preserved':observed,'directory_preserved':(out/'report.json').is_dir()},indent=2))
    assert result.returncode==2 and all(observed.values()) and (out/'report.json').is_dir()
