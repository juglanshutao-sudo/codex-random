"""Match public blind metadata against a clean exported project and the exact Git blobs.

Run: python3 audit_manifest.py GIT_REPO FROZEN_COMMIT ARCHIVED_PROJECT > final-manifest.json
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def audit(repo, revision, project):
    commit = git(repo, "rev-parse", "--verify", revision + "^{commit}").decode().strip()
    project_name = "galley-harbor--ad33--p11"
    tree = git(repo, "rev-parse", commit + ":" + project_name).decode().strip()
    raw = (project / "blind-timing.js").read_bytes()
    check(raw == git(repo, "show", f"{commit}:{project_name}/blind-timing.js"), "manifest file bytes")
    prefix = "window.blindTiming="
    text = raw.decode().strip()
    check(text.startswith(prefix) and text.endswith(";"), "manifest envelope")
    entries = json.loads(text[len(prefix):-1])
    levels = json.loads((project / "audio/windows/levels.json").read_bytes())
    check(len(entries) == len(levels) == 6, "cue count")
    checks = []
    for i, (row, original) in enumerate(zip(entries, levels), 1):
        check(row["number"] == original["number"] == i, f"cue {i}")
        check(set(row) == {"number", "start_frame", "frames", "anchor_offset", "source_sha256"}, f"unexpected public field at {i}")
        for field in ("start_frame", "frames", "anchor_offset"):
            check(row[field] == original[field], f"cue {i} {field}")
        check(set(row["source_sha256"]) == {"one", "two", "dry"}, f"source labels at {i}")
        for part, expected in row["source_sha256"].items():
            name = f"audio/windows/{i:02d}/{part}.flac"
            blob = git(repo, "rev-parse", f"{commit}:{project_name}/{name}").decode().strip()
            from_git = hashlib.sha256(git(repo, "cat-file", "blob", blob)).hexdigest()
            disk = hashlib.sha256((project / name).read_bytes()).hexdigest()
            check(expected == from_git == disk, f"digest disagreement for {name}")
            checks.append(dict(cue=i, asset=name, git_blob=blob, git_blob_bytes_sha256=from_git,
                               archive_file_sha256=disk, manifest_sha256=expected))
    return dict(kind="TECH_ONLY_ARCHIVE_DIGEST_CHECK", commit=commit, project_tree=tree,
                manifest_sha256=hashlib.sha256(raw).hexdigest(), passed=len(checks), assets=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("revision")
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.repo, args.revision, args.archive), indent=2))
