"""Replay a normal usage path per project. See each project's README for dependencies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[3]
CASES = {
    "P01": ["experiment.py inspect examples/two-worlds.csv", "benchmark.py evidence/trials.csv @/theory"],
    "P02": ["berth.py replay --input examples/four-items.json", "berth.py ablate --out @/ablation"],
    "P03": ["census.py case 1 3 5 4", "verify.py evidence/v1"],
    "P04": ["spoke.py --length .240 --mu .0199758168878507 --modes 1 2 3 4 --hz 421.4952 869.8710 1369.3722 1939.9449"],
    "P05": ["turnrest.py examples/rehearsal.mxl --explain --compare examples/final.musicxml"],
    "P06": ["catalog_mender.py refresh examples/messages.pot examples/pl.po -o @/next.po"],
    "P07": ["reciprocal.py --format csv examples/A.log examples/B.log examples/C.log"],
    "P08": ["grade_parcel.py pack examples/shots.csv examples/night-train.ccc @/parcel", "grade_parcel.py verify @/parcel --sources examples/shots.csv examples/night-train.ccc"],
    "P09": ["node tests/engine.cjs", "node tests/contention.cjs", "node tests/dispatch.cjs"],
    "P10": ["node tests/referee.cjs", "node tests/match.cjs", "node tests/tactics.cjs"],
    "P11": ["folio.py render examples/tide @/proof", "verify.py examples/tide @/proof", "folio.py calibrate examples/tide examples/simulated-patches.csv @/calibrated --kind simulated --source batch-replay", "folio.py render @/calibrated @/calibrated-proof", "verify.py @/calibrated @/calibrated-proof"],
    "P12": ["cadence.py render bobbin --out @/bobbin", "verify.py @/bobbin --receipt evidence/receipts/bobbin.json", "practice.py @/bobbin --out @/study"],
    "P13": ["court.py solve examples/chain.cnf -o @/certificate.json", "court.py verify examples/chain.cnf @/certificate.json", "court.py alternatives examples/rehearsal.cnf -o @/alternatives"],
    "P14": ["rate.py analyze examples/framer.json -o @/fifo.json", "rate.py verify examples/framer.json @/fifo.json", "rate.py optimize examples/batching.json -o @/optimized.json", "rate.py verify examples/batching.json @/optimized.json"],
    "P15": ["cadence.py fit examples/calibration.csv @/fit.json --bands 4", "cadence.py infer @/fit.json examples/holdout.csv @/review.csv", "cadence.py shifts examples/labeled.json evidence/v3/overlap-8180.csv @/shifts.csv"],
    "P16": ["foundry.py examples/tide-gate.json @/sculpture", "foundry.py examples/tide-gate-conflict.json @/supported --support top 3 3 0"],
}


def replay(slot):
    directory, = ROOT.glob("*--a83f6b--" + slot.lower())
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1")
    with tempfile.TemporaryDirectory(prefix="lab-replay-") as tmp:
        for command in CASES[slot]:
            args = [s.replace("@/", tmp + "/") for s in shlex.split(command)]
            if args[0] != "node":
                args = [sys.executable, "-B", *args]
            result = subprocess.run(args, cwd=directory, env=environment,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode:
                detail = (result.stderr or result.stdout).decode(errors="replace")
                raise SystemExit(f"{slot} failed ({result.returncode}) on {command}\n{detail}")
        # Temporary export digests enable comparisons in the same dependency environment.
        files = {f.relative_to(tmp).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                 for f in sorted(Path(tmp).rglob("*")) if f.is_file()}
        return {"commands": CASES[slot], "export_sha256": files}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", metavar="P01..P16")
    slots = parser.parse_args().slots or list(CASES)
    if any(slot not in CASES for slot in slots):
        parser.error("unknown slot")
    print(json.dumps({slot: replay(slot) for slot in slots}, indent=2))
