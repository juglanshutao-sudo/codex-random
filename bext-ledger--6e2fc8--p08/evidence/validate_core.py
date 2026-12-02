"""Reproduce the FADGI field sample -> real MetaEdit CORE -> read-only receipt."""
import csv
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile


APP = Path(__file__).resolve().parents[1] / "ledger.py"
SHA = "6c22a568e9de54b662fbc31c48745d13745fa3401bcda7c10ce0372516e92a20"


def run(command, cwd, expected=0):
    p = subprocess.run(command, cwd=cwd, capture_output=True)
    if p.returncode != expected:
        raise RuntimeError((command, p.returncode, p.stderr.decode(), p.stdout[:200]))
    return p.stdout


def verify(tool, source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
        raise ValueError("source SHA-256 mismatch")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "deposit").mkdir()
        (root / "delivery").mkdir()
        sender = Path("deposit") / source.name
        shutil.copyfile(source, root / sender)
        version = run([tool, "--version"], root).decode().strip()
        run([tool, "--OriginatorReference=DEMO-ACCESSION-FADGI-0003", sender], root)
        (root / "catalog.csv").write_bytes(run([sys.executable, APP, "snapshot", "deposit"], root))
        core = root / "core.csv"
        core.write_bytes(run([tool, "--out-core", sender], root))
        with core.open(newline="") as f:
            reader = csv.DictReader(f)
            fields, row = reader.fieldnames, next(reader)
        assert row["IENG"] == "Dave Walker" and row["OriginatorReference"] == "DEMO-ACCESSION-FADGI-0003"
        shutil.copyfile(root / sender, root / "delivery" / "renamed.wav")
        check = [sys.executable, APP, "audit", "catalog.csv", "delivery", "--core", "core.csv"]
        clean = json.loads(run(check, root))
        assert clean["finding_counts"] == {"renamed": 1}
        row["Description"] = "New authority title, accession review"
        with core.open("w", newline="") as f:
            writer = csv.DictWriter(f, fields)
            writer.writeheader()
            writer.writerow(row)
        edited = json.loads(run(check, root, expected=1))
        assert edited["finding_counts"] == {"core_disagrees": 1, "renamed": 1}
        assert set(edited["assets"][0]["core"]["differences"]) == {"Description"}
        p = [sys.executable, APP, "snapshot", "delivery"]
        import io
        receiver = next(csv.DictReader(io.StringIO(run(p, root).decode())))
        assert receiver["pcm_sha256"] == "52119d6ccbe2a0e2c81a511ee0fafeed738e7f5e1002d97851b7d359f61b29c1"
        print(json.dumps({"tool": version, "source_sha256": SHA, "observed_pcm_sha256": receiver["pcm_sha256"],
                          "unmodified_core_export": clean, "after_editing_only_external_description": edited},
                         indent=2))


if __name__ == "__main__":
    verify(sys.argv[1], Path(sys.argv[2]).resolve())
