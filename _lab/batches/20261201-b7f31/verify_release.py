"""Verify this batch in a Git revision, including sparse checkouts."""
import argparse
import json
import posixpath
import subprocess


BATCH = "20261201-b7f31"
RESEARCH = {"P01", "P02", "P03", "P04", "P15"}


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", nargs="?", default="HEAD")
    ref = git("rev-parse", "--verify", parser.parse_args().revision + "^{commit}")
    paths = set(git("ls-tree", "-r", "--name-only", ref).splitlines())
    records = sorted(p for p in paths if "--b7f31--p" in p and p.endswith("/project.json"))
    expected = {f"P{i:02}" for i in range(1, 17)}
    seen = set()
    for record in records:
        folder = posixpath.dirname(record)
        data = json.loads(git("show", f"{ref}:{record}"))
        slot = data["slot"]
        require(slot in expected and slot not in seen, f"Unexpected slot in {record}")
        seen.add(slot)
        require(data["project_id"] == f"{BATCH}-{slot}" and data["project_path"] == folder,
                f"Identity mismatch in {record}")
        source = data["verified_commit"]
        git("merge-base", "--is-ancestor", source, ref)
        require(git("rev-parse", f"{source}:{folder}") == data["verified_project_tree"],
                f"Verification tree mismatch in {folder}")
        changed = set(git("diff", "--name-only", source, ref, "--", folder).splitlines())
        require(changed <= {record, f"{folder}/README.md"}, f"Unreviewed changes in {folder}: {changed}")
        reports = {posixpath.normpath(posixpath.join(folder, p)) for p in data["independent_reviews"]}
        prefix = f"_lab/batches/{BATCH}/reviews/{slot}-"
        require(all(p.startswith(prefix) and p in paths for p in reports), f"Missing review for {slot}")
        reviewers = {p[len(prefix):-3] for p in reports}
        require(slot.lower() not in reviewers and len(reviewers) >= (3 if slot in RESEARCH else 1),
                f"Review assignment mismatch in {slot}")
        require(f"{folder}/{data['demo']}" in paths, f"Missing demo in {slot}")
        print(slot, data['name'], source[:10], ','.join(sorted(reviewers)))
    require(seen == expected, f"Absent slots: {sorted(expected-seen)}")
    print(f"Verified {len(seen)} project records at {ref}")


if __name__ == "__main__":
    main()
