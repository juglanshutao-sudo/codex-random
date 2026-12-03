"""Verify the signed release and separate body, artifact and unsigned cases."""
from pathlib import Path
import subprocess
import sys
import tempfile

p = Path(sys.argv[1]).resolve()
s = p / "examples/signed"
clean = p / "examples/clean"
def run(args, expected):
    proc = subprocess.run(list(map(str,args)), text=True, capture_output=True)
    print("$", *args, "rc", proc.returncode)
    print(proc.stdout, proc.stderr)
    assert proc.returncode == expected
    return proc.stdout

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    ring = s / "demo-key.asc"
    signed = s / "paper-folio.changes"
    cli = [sys.executable,"-B",p / "triptych.py","--root",tmp,"--keyring",ring]
    artifact = next(clean.glob("*.deb"))
    copy = tmp / artifact.name
    copy.write_bytes(artifact.read_bytes())
    run(["sqv","--version"],0)
    run(["sqv","--cleartext","--keyring",ring,"--output",tmp/"plaintext",signed],0)
    print("native verified plaintext matches original manifest",
          (tmp / "plaintext").read_text().rstrip("\n") == next(clean.glob("*.changes")).read_text().rstrip("\n"))
    assert "cleartext-signature-verified" in run([*cli,signed],0)
    copy.write_bytes(copy.read_bytes() + b"x")
    assert "cleartext-signature-verified" in run([*cli,signed],1)
    bad = tmp / "changed.changes"
    bad.write_text(signed.read_text().replace("836", "837", 1))
    run([*cli,bad],2)
    run([*cli,next(clean.glob("*.changes"))],2)
