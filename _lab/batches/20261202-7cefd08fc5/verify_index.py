"""Check the batch's catalogue, paths and declared evidence from the repository root."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify():
    tracking = read(HERE / "tracking.json")
    expected_slots = {f"P{i:02}" for i in range(1, 17)}
    if set(tracking) != expected_slots:
        raise ValueError("Batch slots must cover P01 to P16 exactly once")
    catalog = read(ROOT / "_lab/catalog/projects.json")
    by_id = {}
    for item in catalog:
        if item.get("batch_id") == HERE.name:
            identity = item["project_id"]
            if identity in by_id:
                raise ValueError(f"Duplicate project in catalog: {identity}")
            by_id[identity] = item
    expected_ids = {f"{HERE.name}-{slot}" for slot in expected_slots}
    if set(by_id) != expected_ids:
        raise ValueError("Central catalog differs from batch slots")
    for slot, entry in sorted(tracking.items()):
        directory = ROOT / entry["path"]
        source = directory / "project.json"
        record = read(source)
        row = by_id[f"{HERE.name}-{slot}"]
        if row["source_sha256"] != hashlib.sha256(source.read_bytes()).hexdigest():
            raise ValueError(f"Stale catalog entry: {slot}")
        if (row["path"], record["slot"], row["status"]) != (
                entry["path"], slot, entry["status"]):
            raise ValueError(f"Inconsistent project metadata: {slot}")
        for key in ("demo", "review"):
            if isinstance(record.get(key), str):
                file = (directory / record[key]).resolve()
                if not file.is_relative_to(ROOT) or not file.is_file():
                    raise ValueError(f"Missing {key} for {slot}: {record[key]}")
        print(slot, row["status"], row["path"])
    print(f"Verified {len(by_id)} project records")


if __name__ == "__main__":
    verify()
