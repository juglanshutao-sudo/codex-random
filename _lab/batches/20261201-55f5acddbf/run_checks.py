"""Run the 55f5 batch's acceptance suite on isolated copies of committed product trees.

python run_checks.py --repo /path/to/checkout --output verification.json
Dependencies: Git, Python 3.12+, Node.js, Chromium at /usr/bin/chromium,
Python Playwright, Pillow, fontTools, NumPy, SciPy, scikit-learn. No installation
or remote fetch is performed. The browser tests use random loopback ports.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import gzip
import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time

BATCH = "20261201-55f5acddbf"
HERE = Path(__file__).resolve().parent
SLOTS = [f"P{i:02}" for i in range(1, 17)]
UI = {
    "P09": ["spike.mjs", "engine.mjs", "study.mjs", "keyboard.py", "browser.py"],
    "P10": ["solid.mjs", "sheet.mjs", "precision.mjs", "stock.mjs", "exact-stock.mjs",
            "browser.py captures"],
    "P11": ["spike.cjs", "browser.py", "review.py", "workflow.py"],
    "P12": ["engine.mjs", "inspection.mjs", "browser.py", "review.py", "editions.py"],
}
# Commands are an explicit acceptance contract. No project-supplied shell is run.
CLI = {
    "P01": "clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8",
    "P02": "turnwitness.py 0 0 134217728 134217729 134217729 134217730",
    "P03": "decay.py examples/voices-room1.wav --start 1.01 --end 1.50 --shape",
    "P04": "seatforge.py examples/crossing.json",
    "P05": "logstride.py examples/lasio-wrapped.las --out ticket",
    "P06": "meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline",
    "P07": "ascenderscope.py examples/DejaVuSansMono.ttf --policy win --limit 3",
    "P08": "licensefork.py expr 'MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)' --policy examples/policy.json --explain",
    "P13": "lantern.py 'G (request -> F ack)' examples/retry.json --proof",
    "P14": "unitquill.py --constraints examples/rc.uq",
    "P15": "evidence/workflow.py",
    "P16": "camfolio.py examples/index-wheel.json --out run/nominal",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def copy_tree(repo, revision, project, work):
    """Extract only ordinary versioned files. Local uncommitted changes are excluded."""
    tree = run_git(repo, "rev-parse", f"{revision}:{project}").decode().strip()
    entries = run_git(repo, "ls-tree", "-r", "-z", tree).split(b"\0")
    code = [entry for entry in entries if entry and
            entry.split(b"\t", 1)[1] not in {b"project.json", b"README.md"}]
    packet = run_git(repo, "archive", "--format=tar", tree)
    with tarfile.open(fileobj=io.BytesIO(packet), mode="r:") as archive:
        for entry in archive:
            if not (entry.isdir() or entry.isfile()):
                raise ValueError(f"unsupported archive member: {entry.name}")
            archive.extract(entry, work, filter="data")
    return tree, sha(b"\0".join(code))


def invoke(argv, work, env, timeout):
    """A timed-out browser run must release its child browser and HTTP server."""
    with subprocess.Popen(argv, cwd=work, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise TimeoutError(f"subprocess exceeded {timeout}s")
        return process.returncode, stdout, stderr


# These fields depend on host and scheduling. All other output fields are compared.
P02_VARIABLE = {"platform", "python", "ns_per_call_raw", "ns_per_call_median",
                "filtered_over_exact", "H2_supported_on_this_run"}


def stable_geometry(data):
    if isinstance(data, list):
        return [stable_geometry(value) for value in data]
    if isinstance(data, dict):
        return {k: stable_geometry(v) for k, v in data.items() if k not in P02_VARIABLE}
    return data


def compare_output(kind, actual, expected):
    if kind == "geometry":
        left = stable_geometry(json.loads(actual))
        right = stable_geometry(json.loads(expected))
        actual, expected = [json.dumps(x, sort_keys=True).encode() for x in (left, right)]
    elif kind == "json":
        actual, expected = [json.dumps(json.loads(x), sort_keys=True).encode()
                            for x in (actual, expected)]
    elif kind == "gzip":
        actual, expected = [gzip.decompress(x) for x in (actual, expected)]
    if actual != expected:
        raise ValueError(f"expected {sha(expected)}, produced {sha(actual)} ({kind})")
    return sha(actual)


def recipe(slot):
    """Return commands and (new output, archived reference, comparison) tuples."""
    steps = []

    def add(label, command, pairs=()):
        steps.append((label, shlex.split(command), list(pairs)))

    def dataset(command, dest, archive, names):
        pairs = [(dest + "/" + name, archive + "/" + name,
                  "gzip" if name.endswith(".gz") else "bytes") for name in names.split()]
        add("raw evidence replay", command, pairs)

    if slot in UI:
        for test in UI[slot]:
            prog = "python" if ".py" in test else "node"
            add("Chromium workflow" if prog == "python" else "engine checks",
                prog + " tests/" + test)
        return steps

    unit_dir = "tests" if slot in {"P04", "P16"} else "."
    add("unit tests", "python -m unittest discover -s " + unit_dir)
    add("published example workflow", "python " + CLI[slot])
    if slot == "P01":
        dataset("python clockscatter.py experiment run/frozen", "run/frozen", "evidence/frozen",
                "summary.csv decisions.json replicates.csv.gz")
        add("analytic moments", "python theory.py evidence/frozen/summary.csv",
            [("stdout", "evidence/theory.csv", "bytes")])
    elif slot == "P02":
        for file, ref in (("experiment", "v1-primary"), ("mixture", "v2-mixture"),
                          ("scaling", "v3-scaling")):
            add("raw numerical replay", f"python {file}.py",
                [("stdout", f"evidence/{ref}.json", "geometry")])
    elif slot == "P03":
        dataset("python study.py run/grid", "run/grid", "evidence/v1",
                "grid.csv adverse.csv summary.json example.wav")
        dataset("python profile_study.py run/shape", "run/shape", "evidence/v3",
                "shape-cases.csv shape-summary.json measured-crops.json")
    elif slot == "P04":
        dataset("python study.py --out run/study", "run/study", "evidence",
                "summary.json panel.jsonl exhaustive.jsonl.gz")
        dataset("python frontier_study.py --out run/frontier", "run/frontier", "evidence",
                "frontier-summary.json frontier-oracle.jsonl.gz frontier-panel.jsonl.gz")
    elif slot == "P08":
        add("public SPDX inventory", "python licensefork.py compare examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json --candidate-policy examples/proposed-policy.json --json",
            [("stdout", "evidence/release-policy-comparison.json", "json")])
    elif slot == "P13":
        for file, ref in (("experiment", "v0"), ("verify", "v1")):
            add("trace oracle replay", f"python {file}.py", [("stdout", f"evidence/{ref}.json", "json")])
    elif slot == "P14":
        add("algebra oracle replay", "python oracle.py", [("stdout", "evidence/v0-oracle.json", "json")])
    elif slot == "P16":
        dataset("python study.py --out run/study", "run/study", "evidence/study",
                "measurements.csv full_cycles.csv decisions.json")
    return steps


def verify_slot(repo, revision, slot, project):
    result = {"slot": slot, "path": project, "source_commit": revision, "checks": []}
    with tempfile.TemporaryDirectory(prefix="batch55-" + slot + "-") as tmp:
        base = Path(tmp)
        work = base / project
        work.mkdir()
        result["tree"], result["code_blob_list_sha256"] = copy_tree(repo, revision, project, work)
        meta = json.loads((work / "project.json").read_text())
        if meta.get("slot") != slot or meta.get("batch_id") != BATCH:
            raise ValueError(f"project identity mismatch {project}")
        work.joinpath("run").mkdir(exist_ok=True)
        env = {**os.environ, "TMPDIR": str(base), "PYTHONDONTWRITEBYTECODE": "1",
               "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
               "MPLCONFIGDIR": str(base / "mpl"), "XDG_CACHE_HOME": str(base / "cache")}
        for label, command, pairs in recipe(slot):
            display = shlex.join(command)
            argv = [sys.executable, "-B", *command[1:]] if command[0] == "python" else command
            row = {"label": label, "command": display}
            start = time.monotonic()
            try:
                rc, stdout, stderr = invoke(argv, work, env, 360)
                row["exit"] = rc
                # The SPDX fixture intentionally contains packages needing a human review.
                row["expected_exit"] = 1 if label == "public SPDX inventory" else 0
                if rc != row["expected_exit"]:
                    raise ValueError((stderr or stdout).decode(errors="replace")[-1400:].replace(str(base), "<tmp>"))
                if label == "unit tests":
                    match = re.search(rb"Ran (\d+) tests? in ", stderr)
                    if not match or not int(match[1]):
                        raise ValueError("unit discovery ran zero tests")
                    row["unit_tests"] = int(match[1])
                row["stdout_bytes"] = len(stdout)
                if pairs:
                    row["reproduced"] = {}
                for output, reference, kind in pairs:
                    data = stdout if output == "stdout" else (work / output).read_bytes()
                    digest = compare_output(kind, data, (work / reference).read_bytes())
                    row["reproduced"][reference] = {"comparison": kind, "sha256": digest}
                row["passed"] = True
            except (OSError, ValueError, TimeoutError) as error:
                row.update(passed=False, error=str(error))
                print(f"{slot} {display}: {error}", file=sys.stderr, flush=True)
            row["seconds"] = round(time.monotonic() - start, 3)
            result["checks"].append(row)
    result["passed"] = all(r["passed"] for r in result["checks"])
    return result


def version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    parser.add_argument("--ref", default="HEAD", help="checkout revision containing the batch")
    parser.add_argument("--slots", nargs="+", choices=SLOTS, default=SLOTS)
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--output", type=Path, default=HERE / "verification.json")
    args = parser.parse_args()
    root = args.repo.resolve()
    head = run_git(root, "rev-parse", "--verify", f"{args.ref}^{{commit}}").decode().strip()
    release = f"{head}:_lab/batches/{BATCH}/releases.json"
    probe = subprocess.run(["git", "-C", str(root), "show", release], capture_output=True)
    if probe.returncode == 0:
        records = json.loads(probe.stdout)["projects"]
        sources = {r["slot"]: (r["code_commit"], r["path"]) for r in records}
        selection = "committed releases.json code_commit"
    else:
        names = run_git(root, "ls-tree", "--name-only", head).decode().splitlines()
        sources = {}
        for path in names:
            match = re.search(r"--55f5--(p\d\d)$", path)
            if match:
                slot = match[1].upper()
                if slot in sources:
                    parser.error(f"duplicate {slot} in source tree")
                sources[slot] = (head, path)
        selection = "committed project trees at pinned ref"
    slots = sorted(set(args.slots))
    if set(slots) - sources.keys():
        parser.error("missing projects: " + ", ".join(sorted(set(slots) - sources.keys())))
    report = {"batch_id": BATCH, "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source_selection": selection, "checkout_commit": head,
              "binding": "SHA-256 of NUL-separated git ls-tree -r -z entries excluding top-level README.md and project.json",
              "comparisons": {"bytes": "exact bytes", "gzip": "decompressed bytes",
                              "json": "JSON values", "geometry": "JSON values excluding runtime fields " +
                                ", ".join(sorted(P02_VARIABLE))},
              "runner_sha256": sha(Path(__file__).read_bytes()), "parallel_projects": args.jobs,
              "timeout_per_check_seconds": 360,
              "environment": {"python": platform.python_version(), "os": platform.platform(),
                              "packages": {n: version(n) for n in ("playwright", "fonttools", "Pillow", "numpy", "scipy", "scikit-learn")}},
              "projects": []}
    for name in ("git", "node", "chromium"):
        report["environment"][name] = (subprocess.check_output([name, "--version"], text=True).strip()
                                       if shutil.which(name) else None)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(verify_slot, root, sources[slot][0], slot, sources[slot][1]): slot for slot in slots}
        for future in as_completed(pending):
            slot = pending[future]
            try:
                row = future.result()
            except Exception as error:
                row = {"slot": slot, "passed": False, "error": str(error), "checks": []}
            report["projects"].append(row)
            print(slot, "PASS" if row["passed"] else "FAIL", len(row["checks"]), "checks", flush=True)
    report["projects"].sort(key=lambda row: row["slot"])
    report["passed_projects"] = sum(p["passed"] for p in report["projects"])
    report["total_checks"] = sum(len(p["checks"]) for p in report["projects"])
    report["all_16_passed"] = report["passed_projects"] == len(SLOTS)
    report["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
        tmp.write((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode())
    os.replace(tmp.name, args.output)
    return int(report["passed_projects"] != len(slots))


if __name__ == "__main__":
    sys.exit(main())
