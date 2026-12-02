#!/usr/bin/env python3
"""Verify the 16 projects of batch 20261201-fe49a5ab. Python 3.10+, Node 24.

Run "python3 -B verify.py --repo . --output report.json". For a git archive,
use --source-commit to record its original commit alongside the measured digest.
The report contains complete subprocess output. Exit status 1 means failed checks.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from time import monotonic

BATCH = "20261201-fe49a5ab"
NAMES = ("sumledger", "calibridge", "fillfront", "tickcarry", "cuepair",
         "servicefold", "hduatlas", "brickbill", "tidal-council", "strata-press",
         "fretwalk", "replygrove", "relevance-desk", "wavecue", "lantern-parity",
         "finiteglass")
PATHS = [f"{name}--fe49a5ab--p{i:02d}" for i, name in enumerate(NAMES, 1)]
ENGINE_END = "300 generated fields: deterministic, nonterminal, monotonic hints to target"
RESTORE_END = "Four inconsistent or valid solved records normalized; negative best rejected."


def suites(i):
    if i == 9:
        return [("node_test", ["node", "tests/model.test.mjs"])]
    if i == 10:
        return [("node_test", ["node", "--test", "--test-isolation=none", "tests/model.cjs"])]
    if i == 15:
        return [("assertion_script", ["node", "tests/engine.mjs"]),
                ("assertion_script", ["node", "tests/restore.mjs"])]
    discover = ["discover", "-s", "tests"] if i in (2, 7, 8, 16) else []
    return [("unittest", [sys.executable, "-B", "-m", "unittest", *discover, "-q"])]


def parse_count(kind, command, log):
    if kind == "unittest":
        summary = re.findall(r"^Ran (\d+) tests? in [^\n]+$", log, re.M)
        count = int(summary[-1]) if summary else None
        status = re.findall(r"^(OK|FAILED)(?: \(([^)]*)\))?\s*$", log, re.M)
        fields = dict((k, int(v)) for k, v in re.findall(r"([\w ]+)=(\d+)",
                      status[-1][1].replace(", ", ",") if status else ""))
        return count, fields, bool(status and status[-1][0] == "OK")
    if kind == "node_test":
        fields = {k: int(v) for k, v in re.findall(
            r"^(?:#|ℹ) (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$", log, re.M)}
        count = fields.get("tests")
        # Node can count a file containing zero registered tests as a single
        # successful file-level subtest. Recognize both spec and TAP summaries.
        filename = re.escape(command[-1].replace(chr(92), "/"))
        normalized = log.replace(chr(92), "/")
        if count == 1 and re.search(
                rf"^(?:✔ |ok 1 - ){filename}(?: \([^\n]*\))?$", normalized, re.M):
            fields["file_wrapper_only"] = True
            count = 0
        return count, fields, fields.get("pass", 0) > 0 and fields.get("fail") == 0
    marker = ENGINE_END if command[-1] == "tests/engine.mjs" else RESTORE_END
    completed = marker in log.splitlines()
    return int(completed), {"completion_marker": marker, "observed": completed}, completed


def execute(kind, command, path, env, timeout):
    start = monotonic()
    log, code, errors = "", None, []
    try:
        run = subprocess.run(command, cwd=path, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=timeout)
        log, code = run.stdout.decode("utf-8", "replace"), run.returncode
        if code != 0:
            errors.append(f"exit {code}")
    except subprocess.TimeoutExpired as ex:
        log = (ex.output or b"").decode("utf-8", "replace")
        errors.append(f"timed out after {timeout} seconds")
    except OSError as ex:
        errors.append(str(ex))
    count, details, success = parse_count(kind, command, log)
    if count is None:
        errors.append("missing test count")
    elif count == 0:
        errors.append("zero tests")
    elif kind == "unittest" and details.get("skipped", 0) == count:
        errors.append("all tests skipped")
    if not success:
        errors.append("missing or failed completion summary")
    return {"runner": kind, "command": command, "returncode": code,
            "count": count, "unit": "script" if kind == "assertion_script" else "test",
            "summary": details, "elapsed_seconds": round(monotonic()-start, 4),
            "output": log, "errors": errors, "passed": not errors}


def source_files(root):
    state = {}
    caches = set()
    for name in PATHS:
        for path in (root/name).rglob("*"):
            key = path.relative_to(root).as_posix()
            if path.name == "__pycache__" or path.suffix in (".pyc", ".pyo"):
                caches.add(key)
            if path.is_symlink():
                state[key] = "symlink:" + os.readlink(path)
            elif path.is_file():
                state[key] = sha256(path.read_bytes()).hexdigest()
    digest = sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest()
    return state, caches, digest


def detect_root():
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        for path in (start, *start.parents):
            if (path/PATHS[0]).is_dir():
                return path
    return Path.cwd()


def query(command, cwd):
    try:
        proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=10)
        return proc.stdout.strip() if not proc.returncode else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="repository root or extracted archive root")
    parser.add_argument("--output", type=Path, help="JSON report (default: stdout)")
    parser.add_argument("--source-commit", help="original full git SHA for an exported source tree")
    parser.add_argument("--timeout", type=int, default=300, help="positive per-command timeout in seconds")
    args = parser.parse_args()
    root = (args.repo or detect_root()).resolve()
    if args.timeout <= 0 or not root.is_dir():
        parser.error("repo must exist and timeout must be positive")
    if args.source_commit and not re.fullmatch("[0-9a-fA-F]{40}", args.source_commit):
        parser.error("--source-commit requires a 40-character SHA")
    if args.output and any(args.output.resolve().is_relative_to(root/name) for name in PATHS):
        parser.error("choose an output outside the 16 project directories")
    env = os.environ.copy()
    env.update(PYTHONDONTWRITEBYTECODE="1", NO_COLOR="1")
    env.pop("FORCE_COLOR", None)
    started = datetime.now(timezone.utc).isoformat()
    start = monotonic()
    before, caches_before, digest = source_files(root)
    rows = []
    for i, name in enumerate(PATHS, 1):
        runs = [execute(kind, cmd, root/name, env, args.timeout) for kind, cmd in suites(i)]
        rows.append({"slot": f"P{i:02d}", "path": name, "runs": runs,
                     "passed": all(run["passed"] for run in runs)})
    after, caches_after, final_digest = source_files(root)
    changes = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    new_cache = sorted(caches_after - caches_before)
    totals = Counter()
    for row in rows:
        for run in row["runs"]:
            totals[run["unit"]] += run["count"] or 0
    commit = args.source_commit or (query(["git", "rev-parse", "HEAD"], root)
                                    if (root/".git").exists() else None)
    report = {"batch": BATCH, "started_utc": started, "repo": str(root),
              "source_commit": commit, "commit_source": "argument" if args.source_commit else "repository",
              "elapsed_seconds": round(monotonic()-start, 4),
              "environment": {"platform": platform.platform(), "python": sys.version,
                              "python_executable": sys.executable, "node": query(["node", "--version"], root),
                              "node_executable": shutil.which("node"), "numpy": version("numpy"),
                              "scipy": version("scipy"), "PYTHONDONTWRITEBYTECODE": "1"},
              "source_check": {"before_sha256": digest, "after_sha256": final_digest,
                               "source_files_before": len(before), "changed_paths": changes,
                               "cache_paths_before": sorted(caches_before), "cache_paths_new": new_cache},
              "projects": rows, "projects_passed": sum(r["passed"] for r in rows),
              "projects_total": len(rows), "measured_counts": dict(totals),
              "passed": all(r["passed"] for r in rows) and not changes and not new_cache}
    raw = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(raw, encoding="utf-8")
    else:
        sys.stdout.write(raw)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
