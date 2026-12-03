"""Reopen a non-default blind edition and check invalid playback inputs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
def command(*args):
    return subprocess.run([sys.executable, "-B", str(root/"aperture.py"), *map(str,args)],
                          capture_output=True,text=True,env=dict(os.environ, SDL_AUDIODRIVER="dummy"))

with tempfile.TemporaryDirectory() as t:
    base = Path(t)
    first,second = base/"seed7",base/"reopen"
    for source,output,extra in [(root/"examples/triptych.json",first,["--seed","7"]),
                                (first/"score.json",second,[])]:
        result = command("render",source,output,*extra)
        assert result.returncode == 0, result.stderr
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in first.iterdir()}
    assert hashes == {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in second.iterdir()}
    assert json.loads((second/"score.json").read_text())["listening_seed"] == 7
    bad = base/"bad"
    bad.mkdir()
    results = {}
    for label,content in [("missing",None),("invalid",b"broken"),("truncated",(first/"blind.wav").read_bytes()[:80])]:
        if content is not None:
            (bad/"blind.wav").write_bytes(content)
        result = command("listen",bad,"--blind")
        assert result.returncode != 0 and result.stderr.strip(), (label,result)
        results[label] = result.returncode
    print(json.dumps(dict(seed=7,matching_files=hashes,invalid_audio_exit_codes=results),indent=2))
