"""Replay the public two-wheel case using two already-downloaded files."""
from pathlib import Path
import hashlib
import subprocess
import sys

expected = {
    "PyJWT-2.10.1-py3-none-any.whl": "dcdd193e30abefd5debf142f9adfcdd2b58004e644f25406ffaebd50bd98dacb",
    "jwt-1.3.1-py3-none-any.whl": "61c9170f92e736b530655e75374681d4fcca9cfa8763ab42be57353b2b203494",
}
directory = Path(sys.argv[1])
for filename, digest in expected.items():
    if hashlib.sha256((directory / filename).read_bytes()).hexdigest() != digest:
        raise SystemExit(f"unexpected bytes in {filename}")
cli = Path(__file__).resolve().parents[1] / "wheelmap.py"
proc = subprocess.run([sys.executable, str(cli), "--format", "json", "--python", "3.12", *expected], cwd=directory)
if proc.returncode != 1:
    raise SystemExit("expected a reported path conflict")
