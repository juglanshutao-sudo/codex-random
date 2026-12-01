#!/usr/bin/env python3
"""Check the historical project index against a Git tree without a checkout."""

import argparse
import json
from pathlib import Path
import subprocess
import sys


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True)


def subtrees(repo, commit):
    rows = git(repo, "ls-tree", "-d", "-z", commit).split("\0")
    result = {}
    for row in filter(None, rows):
        header, name = row.split("\t", 1)
        result[name] = header.split()[2]
    return result


def blob(repo, commit, path):
    result = subprocess.run(
        ["git", "-C", repo, "ls-tree", "-z", commit, "--", path],
        capture_output=True, text=True, check=True,
    )
    if not result.stdout:
        return None
    header, name = result.stdout.removesuffix("\0").split("\t", 1)
    mode, kind, oid = header.split()
    return oid if kind == "blob" and name == path else None


def has_metadata(repo, commit, directory):
    return blob(repo, commit, directory + "/project.json") is not None


def check(args):
    index = json.loads(args.index.read_text(encoding="utf-8"))
    origin = index["snapshot"]
    current = git(args.repo, "rev-parse", "--verify", args.ref + "^{commit}").strip()
    original_trees = subtrees(args.repo, origin)
    current_trees = subtrees(args.repo, current)
    records = index["projects"]
    indexed = {row["directory"] for row in records}
    problems = []
    if len(indexed) != len(records):
        problems.append("Duplicate historical directories")
    for row in records:
        name = row["directory"]
        if original_trees.get(name) != row["source_tree"]:
            problems.append(f"{name}: source tree does not match snapshot")
        if blob(args.repo, origin, row["readme"]) != row["readme_blob"]:
            problems.append(f"{name}: README hash does not match snapshot")
        if not blob(args.repo, origin, row["entrypoint"]):
            problems.append(f"{name}: entrypoint missing from snapshot")
        if not row["summary"] or not row["keywords"]:
            problems.append(f"{name}: missing searchable metadata")
        if current_trees.get(name) != row["source_tree"]:
            problems.append(f"{name}: changed or removed at target, recheck metadata")
    for name in sorted(original_trees.keys() - indexed):
        if name not in args.infrastructure and not has_metadata(args.repo, origin, name):
            problems.append(f"{name}: source directory has no record")
    contemporary = []
    for name in sorted(current_trees.keys() - indexed):
        if has_metadata(args.repo, current, name):
            contemporary.append(name)
        elif name not in args.infrastructure:
            problems.append(f"{name}: unclassified directory has no project.json")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print(f"{len(records)} historical project trees match {current}.")
    print(f"{len(contemporary)} further directories provide project.json.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Git checkout or bare repository")
    parser.add_argument("--ref", default="HEAD", help="Git commit or ref to verify")
    default_index = Path(__file__).with_name("historical-projects.json")
    parser.add_argument("--index", type=Path, default=default_index)
    parser.add_argument(
        "--infrastructure", action="append", default=[], metavar="DIRECTORY",
        help="Explicit non-project top-level directory, repeatable",
    )
    args = parser.parse_args()
    try:
        return check(args)
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as exc:
        parser.exit(2, f"Index check could not run: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
