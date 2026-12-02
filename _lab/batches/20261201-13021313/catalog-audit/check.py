"""Check that the batch's project.json records survive the shared catalogue build.

From the repository root, run python _lab/catalog/build.py, then this script.
By default all selected slots are checked. Pass one or more slot IDs to check
only those records during integration. This checks indexing, not project quality.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

BATCH = Path(__file__).resolve().parents[1]
ROOT = BATCH.parents[2]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(root, batch, slots):
    plan = load(batch / "candidates.json")
    batch_id = plan["batch_id"]
    selected = {p["slot"]: p["slug"] for p in plan["selected"]}
    unknown = set(slots).difference(selected)
    if unknown:
        raise ValueError("unknown slots: " + ", ".join(sorted(unknown)))
    catalog = load(root / "_lab/catalog/projects.json")
    for slot in slots or selected:
        project_id = f"{batch_id}-{slot}"
        matches = [r for r in catalog if r.get("project_id") == project_id]
        if len(matches) != 1:
            raise ValueError(f"{project_id}: expected one catalogue entry, found {len(matches)}")
        row = matches[0]
        path = f"{selected[slot]}--{batch_id.split('-')[-1]}--{slot.lower()}"
        source = f"{path}/project.json"
        if row["source"] != source or row["path"] != path:
            raise ValueError(f"{project_id}: wrong source or project path")
        raw = (root / source).read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["source_sha256"]:
            raise ValueError(f"{project_id}: stale source digest")
        manifest = json.loads(raw)
        for key in ("title", "version", "status", "category", "batch_id", "project_id"):
            if not manifest.get(key) or row.get(key) != manifest[key]:
                raise ValueError(f"{project_id}: missing or stale {key}")
        if manifest["batch_id"] != batch_id or manifest.get("directory") != path:
            raise ValueError(f"{project_id}: batch or directory mismatch")
        if not manifest.get("core_mechanism") or row["summary"] != manifest["core_mechanism"]:
            raise ValueError(f"{project_id}: missing or stale mechanism")
        for key in ("run", "demo", "review"):
            value = manifest.get(key)
            if row.get(key) != value:
                raise ValueError(f"{project_id}: stale {key}")
            if value is not None:
                if not isinstance(value, str) or not value or Path(value).is_absolute():
                    raise ValueError(f"{project_id}: invalid project-relative {key} path")
                target = (root / path / value).resolve()
                if not target.is_relative_to((root / path).resolve()) or not target.is_file():
                    raise ValueError(f"{project_id}: missing or out-of-project {key} target {value}")
    return len(slots or selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", metavar="Pxx")
    try:
        count = check(ROOT, BATCH, parser.parse_args().slots)
    except (KeyError, OSError, ValueError) as exc:
        print(f"Catalog audit failed: {exc}", file=sys.stderr)
        return 1
    print(f"Catalog audit passed for {count} slot(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
