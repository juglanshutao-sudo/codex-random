"""Generate deterministic commits or measure one Byline implementation."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile
import time
import tracemalloc


def git(repo, *args, **kwargs):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(LC_ALL="C", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(["git", "-C", str(repo), *args], check=True, env=env, **kwargs)


def create(repo, size):
    if size < 1:
        raise ValueError("size must be positive")
    repo.mkdir()
    git(repo, "init", "-q", "--template=", "-b", "main", "--object-format=sha1")
    with TemporaryFile() as stream:
        for i in range(size):
            who = i % 12
            payload = f"checkpoint {i}\n".encode()
            header = (f"commit refs/heads/main\ncommitter Author {who} <u{who}@example.invalid> "
                      f"{1600000000 + i} +0000\ndata {len(payload)}\n")
            stream.write(header.encode() + payload + b"\n")
        stream.write(b"done\n")
        stream.seek(0)
        git(repo, "fast-import", "--quiet", stdin=stream)
    (repo / "before.mailmap").write_bytes(b"")
    (repo / "after.mailmap").write_text("".join(
        f"Team {i % 3} <group{i % 3}@example.invalid> <u{i}@example.invalid>\n" for i in range(12)))
    return {"commits": size, "head": git(repo, "rev-parse", "HEAD", capture_output=True,
                                        text=True).stdout.strip()}


def measure(repo, program):
    spec = importlib.util.spec_from_file_location("byline_snapshot", program)
    implementation = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = implementation
    spec.loader.exec_module(implementation)
    tracemalloc.start()
    start = time.monotonic()
    report = implementation.compare(repo, "HEAD", repo / "before.mailmap", repo / "after.mailmap")
    elapsed = time.monotonic() - start
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    comparable = {key: report[key] for key in ("commits", "raw_authors", "before_authors",
                  "after_authors", "moved_commits", "counts", "flows", "splits", "merges", "maps_sha256")}
    outcome = json.dumps(comparable, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()
    return {
        "commits": report["commits"], "changed": report["moved_commits"],
        "identities": [report["before_authors"], report["after_authors"]],
        "head": git(repo, "rev-parse", "HEAD", capture_output=True, text=True).stdout.strip(),
        "program_sha256": hashlib.sha256(program.read_bytes()).hexdigest(),
        "outcome_sha256": hashlib.sha256(outcome).hexdigest(), "python_peak_bytes": peak,
        "elapsed_seconds": round(elapsed, 3), "python": sys.version.split()[0],
        "git": git(repo, "--version", capture_output=True, text=True).stdout.strip(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    new = commands.add_parser("create")
    new.add_argument("repo", type=Path, help="fresh directory")
    new.add_argument("--size", type=int, default=40000)
    run = commands.add_parser("measure")
    run.add_argument("repo", type=Path)
    run.add_argument("--program", type=Path, default=Path(__file__).resolve().parents[1] / "run.py")
    args = parser.parse_args()
    result = (create(args.repo, args.size) if args.operation == "create"
              else measure(args.repo, args.program))
    print(json.dumps(result, sort_keys=True, indent=2))
