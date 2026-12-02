"""Compare the research snapshot with a local Git revision, without checking it out."""

import argparse
import csv
import re
import subprocess
from pathlib import Path


BASE = "36bfbe02b95d71303c9b3cf0722eaac99f820d70"
SOURCE_README = "e972a8aabb2547adc41e30eae16c33c502612f5d"
HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ref", nargs="?", default=BASE)
args = parser.parse_args()


def git(*args):
    return subprocess.check_output(["git", "-C", str(HERE), *args], text=True).strip()


rev = git("rev-parse", "--verify", f"{args.ref}^{{commit}}")
dirs = set(git("ls-tree", "--full-tree", "-d", "--name-only", rev).splitlines())
with (HERE / "projects.tsv").open() as f:
    records = list(csv.DictReader(f, delimiter="\t"))
indexed = {r["directory"] for r in records}
problems = []
if len(indexed) != len(records):
    problems.append("duplicate directory in index")
for new in sorted(dirs - indexed):
    problems.append(f"new directory to classify: {new}")
for missing in sorted(indexed - dirs):
    problems.append(f"removed directory: {missing}")

root_readme = git("show", f"{rev}:README.md")
listed = set(re.findall(r"^\[[^\]]+\]\(([^/)]+)/\) — ", root_readme, re.M))
if git("rev-parse", f"{rev}:README.md") != SOURCE_README:
    problems.append("root README changed; review the 27 root-derived summaries")
for r in records:
    d = r["directory"]
    if d not in dirs:
        continue
    if git("rev-parse", f"{rev}:{d}") != r["project_tree"]:
        problems.append(f"changed project tree: {d}")
    if git("ls-tree", "--full-tree", rev, f"{d}/README.md").split("\t")[0].split()[-1:] != [r["project_readme_blob"]]:
        problems.append(f"changed or missing README: {d}")
    if (d in listed) != (r["root_listed"] == "1"):
        problems.append(f"root listing changed: {d}")
print(f"{rev}: {len(records)} index records; {len(dirs)} top-level directories; {len(listed)} root listings")
for problem in problems:
    print(problem)
raise SystemExit(bool(problems))
