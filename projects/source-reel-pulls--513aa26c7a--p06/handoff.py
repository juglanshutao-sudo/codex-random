"""Seal and verify the four report files for an offline editing handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

FILES = ("pulls.csv", "recut.csv", "diagnostics.csv", "summary.json")


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(131072), b""):
            sha.update(block)
    return sha.hexdigest()


def seal(folder):
    entries = {name: digest(folder / name) for name in FILES}
    manifest = {"format": "source-reel-pulls/1", "sha256": entries}
    (folder / "handoff.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def check(folder):
    manifest = json.loads((folder / "handoff.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("format") != "source-reel-pulls/1":
        raise ValueError("unsupported handoff manifest")
    entries = manifest.get("sha256")
    if not isinstance(entries, dict) or set(entries) != set(FILES):
        raise ValueError("manifest must list all four report files")
    for name in FILES:
        expected = entries[name]
        if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
            raise ValueError(f"invalid digest for {name}")
        if digest(folder / name) != expected:
            raise ValueError(f"integrity mismatch: {name}")
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    if not isinstance(summary, dict) or summary.get("status") not in ("ready", "incomplete"):
        raise ValueError("invalid report status")
    return summary["status"]


def main():
    parser = argparse.ArgumentParser(description="Check a transferred reel pull report and its release status.")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        status = check(args.folder)
        print(f"verified four files; planning status={status}")
        return 0 if status == "ready" else 1
    except (OSError, ValueError) as exc:
        print(f"handoff: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
