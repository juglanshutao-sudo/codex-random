"""Verify the current wheel outside the checkout, without a global installation.

V1 evidence stays in artifacts/package-verify.json; current results use v3/.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel", type=Path, default=ROOT/"artifacts/v3/package/history_witness-1.1.0-py3-none-any.whl")
    parser.add_argument("--output", type=Path, default=ROOT/"artifacts/v3/package-verify.json")
    args = parser.parse_args()
    wheel = args.wheel.resolve()
    with zipfile.ZipFile(wheel) as archive:
        sources = [n for n in archive.namelist() if n.startswith("history_witness/") and n.endswith(".py")]
        mismatches = [n for n in sources if archive.read(n) != (ROOT/n).read_bytes()]
    if mismatches:
        raise RuntimeError(f"wheel/source mismatch: {mismatches}")
    with tempfile.TemporaryDirectory(prefix=".package-check-", dir=ROOT) as tmp:
        target = Path(tmp)/"installed"
        install = subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--target", str(target), str(wheel)], capture_output=True, text=True)
        if install.returncode:
            raise RuntimeError(install.stderr)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(target)
        outcomes = []
        def cli(*items):
            r = subprocess.run([sys.executable, "-B", "-m", "history_witness", *map(str,items)],
                               cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
            if r.returncode:
                raise RuntimeError((items, r.returncode, r.stdout, r.stderr))
            result = json.loads(r.stdout)
            outcomes.append({"command": [str(x).replace(str(ROOT)+"/", "") for x in items],
                             "exit_code": r.returncode,
                             "result": {k:v for k,v in result.items() if k not in ("witness", "trials", "final_trials")}})
            return result
        witness, reduced, reduction, projected = [Path(tmp)/name for name in ("witness.json", "reduced.jsonl", "report.json", "deps.json")]
        cli("check", ROOT/"examples/pending-observed.jsonl", "--witness", witness)
        replayed = cli("replay", witness)
        cli("minimize", ROOT/"examples/set-lost-update.jsonl", "--dependencies", ROOT/"examples/set-lost-update.dependencies.json",
            "--output", reduced, "--report", reduction, "--output-dependencies", projected)
        rechecked = cli("verify-reduction", ROOT/"examples/set-lost-update.jsonl", reduced, reduction,
                        "--dependencies", ROOT/"examples/set-lost-update.dependencies.json")
        probe = '''from history_witness.record import Recorder
from history_witness.search import check
import json
r=Recorder("cas-register",0)
request={"value":1}
r.call("w","write",request,lambda:None)
r.call("r","read",{},lambda:1)
h=r.history(); digest=h.digest
request["value"]=2
assert digest==h.digest==r.history().digest
assert check(h)["status"]=="linearizable"
print(json.dumps({"stable_digest":True,"status":"linearizable"}))
'''
        capture = subprocess.run([sys.executable, "-B", "-c", probe], cwd=tmp, env=env, capture_output=True, text=True, timeout=20)
        if capture.returncode:
            raise RuntimeError(capture.stderr)
        report = {"wheel": wheel.name, "wheel_sha256": sha256(wheel.read_bytes()).hexdigest(),
                  "isolated_install_exit": install.returncode, "outside_source_cwd": True,
                  "packaged_source_files": len(sources), "source_mismatches": mismatches,
                  "capture_regression": json.loads(capture.stdout), "replay_valid": replayed["valid"],
                  "reduction_verified": rechecked["valid"], "commands": outcomes}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2)+"\n")
        print(json.dumps({k:v for k,v in report.items() if k != "commands"}, sort_keys=True))


if __name__ == "__main__":
    main()
