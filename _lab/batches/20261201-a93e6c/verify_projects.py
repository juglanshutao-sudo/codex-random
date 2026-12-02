"""Re-run selected release receipts in isolated copies of their recorded Git trees."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="e.g. P01 P07, otherwise all sixteen")
    parser.add_argument("--log-dir", type=Path, help="retain per-project stdout and stderr")
    args = parser.parse_args()
    requested = {s.upper() for s in args.slots} or {f"P{i:02}" for i in range(1, 17)}
    metas = {m["slot"]: m for p in ROOT.glob("*--a93e6c--p*/project.json")
             for m in [json.loads(p.read_text(encoding="utf-8"))]}
    if requested - metas.keys():
        parser.error(f"unknown slots {sorted(requested - metas.keys())}")
    if args.log_dir:
        args.log_dir.mkdir(exist_ok=True, parents=True)
    for slot in sorted(requested):
        meta = metas[slot]
        spec = meta["code_version"] + ":" + meta["project_path"]
        print(slot, spec, flush=True)
        content = subprocess.check_output(["git", "archive", spec], cwd=ROOT)
        with tempfile.TemporaryDirectory(prefix=slot.lower() + "-release-") as tmp:
            folder = Path(tmp) / "project"
            folder.mkdir()
            with tarfile.open(fileobj=io.BytesIO(content)) as bundle:
                bundle.extractall(folder, filter="data")
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg",
                   "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
            log = args.log_dir / (slot + ".txt") if args.log_dir else Path(tmp) / "verification.txt"
            with log.open("w", encoding="utf-8") as out:
                print(f"{slot} {spec}", file=out, flush=True)
                for command in meta["verify_commands"]:
                    print("$", *command, file=out, flush=True)
                    result = subprocess.run(command, cwd=folder, env=env, stdout=out,
                                            stderr=subprocess.STDOUT)
                    if result.returncode:
                        print(f"{slot} exited {result.returncode}: {command}", file=sys.stderr)
                        print(log.read_text(errors="replace")[-3500:], file=sys.stderr)
                        return 1
                print(f"{slot} passed", file=out)
        print(f"{slot} passed", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
