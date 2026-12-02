"""Run selected project acceptance commands against clean files from a Git revision.

Run from the repository with Python 3.12+. Browser tests use Chromium, Playwright
and (for local servers) a loopback socket. Project-specific dependencies are
listed in the individual READMEs. Each run gets its own temporary directory.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tarfile
import tempfile

UNIT = "python3 -B -m unittest -v"
DISCOVER = "python3 -B -m unittest discover -s tests -v"
BROWSER = "python3 -B tests/browser.py"
# Commands use only fixed repository-owned arguments. Output paths are temporary.
SUITES = {
    "P01": [UNIT, "python3 experiment.py reproduced", "python3 certify.py 24 > reproduced/continuous.json", "diff -qr evidence reproduced"],
    "P02": ["python3 verify.py", "node bench.mjs sensitivity > fresh.csv", "cmp fresh.csv evidence/relaxation.csv"],
    "P03": [UNIT, "python3 -B desk.py benchmark --out reproduced", "diff -qr reference reproduced", "python3 policy.py > fresh.csv", "cmp fresh.csv evidence/weekly-policy.csv"],
    "P04": [UNIT, "python3 experiment.py run --out repro", "cmp repro/frames.csv evidence/frames.csv", "python3 experiment.py replay 2 41 14", "python3 quantized.py --out two-bit", "diff -qr evidence/two-bit two-bit"],
    "P05": [DISCOVER, "python3 inv_delta.py examples/cpython/python-3.12.inv examples/cpython/python-3.13.inv --format json --fail-on never > full.json", "python3 -c \"import json; assert json.load(open('full.json'))['counts'] == json.load(open('evidence/python-full-summary.json'))['counts']\""],
    "P06": [UNIT, "python3 exif_frames.py inspect examples/raw.json --photos examples/photos -o frames.json", "python3 exif_frames.py map examples/raw.json --photos examples/photos --from raw -o display.json", "python3 exif_frames.py map display.json --manifest frames.json --from display -o restored.json"],
    "P07": [DISCOVER, "python3 portpaper.py fixtures/thru-100-excerpt.s2p result --passivity-tol 0.001", "cmp result/passivity.csv evidence/passivity.csv"],
    "P08": [DISCOVER, "python3 seam_atlas.py fixtures/kilo.geojson cut --bbox", "python3 -c \"import json; assert 'bbox' in json.load(open('cut/geometry.geojson'))\""],
    "P09": ["node tests/engine.mjs", "node tests/endgames.mjs", BROWSER],
    "P10": ["node tests/core.cjs", "node tests/plot.cjs", BROWSER],
    "P11": ["node tests/core.cjs", "python3 tests/printcheck.py", BROWSER],
    "P12": [DISCOVER, "python3 court.py check fixtures/diamond.json --proof > proof.json", "python3 court.py verify fixtures/diamond.json proof.json", "python3 court.py verify fixtures/coco-self.json evidence/self.proof.json"],
    "P13": [DISCOVER, "python3 lantern.py fit fixtures/federalist.jsonl reproduced", "diff -qr evidence/edition reproduced", "python3 lantern.py predict reproduced/model.json.gz --input fixtures/unseen.jsonl > projections.jsonl", "cmp projections.jsonl evidence/new-projections.jsonl", "python3 stability.py fixtures/federalist.jsonl reproduced > stability.json", "cmp stability.json evidence/stability.json"],
    "P14": [DISCOVER, "python3 stable_pair.py partners fixtures/partner-gap.json A --side left > partners.json", "cmp partners.json evidence/partners.json"],
    "P15": [DISCOVER, "python3 beat.py examples/decade.net examples/decade.json --vcd counter.vcd > counter.csv", "cmp counter.csv evidence/decade.csv", "python3 tests/read_wave.py counter.csv counter.vcd", "python3 tests/hdl_reference.py"],
    "P16": ["node tests/probe.cjs --full", "node tests/game.cjs", "node tests/strategies.cjs > strategies.json", "cmp strategies.json evidence/strategies.json", BROWSER],
}


def run_slot(root, revision, slot):
    paths = subprocess.check_output(["git", "ls-tree", "-d", "--name-only", revision],
                                    cwd=root, text=True).splitlines()
    directory, = [name for name in paths if name.endswith("--4326--" + slot.lower())]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1",
           "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    results = []
    with tempfile.TemporaryDirectory(prefix="lab-replay-") as tmp:
        archive = Path(tmp) / "source.tar"
        subprocess.run(["git", "archive", "-o", str(archive), revision, directory], cwd=root, check=True)
        with tarfile.open(archive) as files:
            files.extractall(tmp, filter="data")
        for command in SUITES[slot]:
            proc = subprocess.run(command, shell=True, cwd=Path(tmp)/directory, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            output = proc.stdout.decode(errors="replace").strip()
            results.append(dict(command=command, exit_code=proc.returncode,
                                output_sha256=hashlib.sha256(proc.stdout).hexdigest(),
                                tail=output[-900:]))
            if proc.returncode:
                break
    return dict(slot=slot, revision=revision, project=directory, commands=results,
                passed=all(row['exit_code'] == 0 for row in results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*")
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    revision = subprocess.check_output(["git", "rev-parse", "--verify", args.revision + "^{commit}"],
                                       cwd=root, text=True).strip()
    slots = args.slots or sorted(SUITES)
    if any(s not in SUITES for s in slots):
        parser.error("unknown slot")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_slot, root, revision, slot) for slot in slots]
        rows = [f.result() for f in futures]
    Path(args.output).write_text(json.dumps(dict(python=platform.python_version(), results=rows),
                                           ensure_ascii=False, indent=2) + "\n")
    for row in rows:
        print(row['slot'], 'PASS' if row['passed'] else row['commands'][-1], flush=True)
    return int(any(not row['passed'] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
