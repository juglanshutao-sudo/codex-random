"""Try to replace a delivered subtitle using an unrepresentable map."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    output = Path(tmp)/"release.vtt"
    good = (ROOT/"evidence/river-release.vtt").read_bytes()
    output.write_bytes(good)
    result = subprocess.run([sys.executable, "retime.py", "apply", "examples/river.vtt",
                             "examples/too-fast.csv", str(output), "--replace", "--json"],
                            cwd=ROOT, capture_output=True, text=True)
    after = output.read_bytes()
    diag = json.loads(result.stderr)
    assert result.returncode == 2 and diag["error"] == "collision" and good == after
    print(json.dumps(dict(returncode=result.returncode, diagnostic=diag,
                          previous_sha256=hashlib.sha256(good).hexdigest(),
                          final_sha256=hashlib.sha256(after).hexdigest()), indent=2))
