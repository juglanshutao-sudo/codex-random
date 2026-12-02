"""Audit batch records and evidence links. Use --release to enforce closure."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import build_gallery

BATCH = build_gallery.BATCH
ROOT = build_gallery.ROOT


def artifact(path):
    file = (ROOT / path).resolve()
    return file.is_relative_to(ROOT) and file.is_file() and file.stat().st_size > 0


def audit(closure):
    problems = []
    counts = Counter()
    records = [json.loads(p.read_text()) for p in sorted(ROOT.glob("*--8fd9--p*/project.json"))]
    if len(records) != 16 or len({p["project_id"] for p in records}) != 16:
        problems.append("Expected 16 distinct canonical records")
    try:
        if (BATCH / "gallery.md").read_text() != build_gallery.render():
            problems.append("Gallery differs from current metadata")
    except (ValueError, OSError) as error:
        problems.append(str(error))
    for record in records:
        slot = record["slot"]
        issue = lambda message: problems.append(f"{slot} {message}")
        if record["batch_id"] != BATCH.name or record["owner"] != "/root/" + slot.lower():
            issue("identity differs from registered assignment")
        counts[record["status"]] += 1
        if record["status"] == "completed":
            counts["research"] += bool(record["exploration"])
            counts["demand"] += bool(record["demand_evidence"])
        if not closure and record["status"] != "completed":
            continue
        if record["status"] != "completed":
            issue(f"state is {record['status']}")
        if not re.fullmatch("[0-9a-f]{40}", str(record.get("verified_code_commit"))):
            issue("missing verified code revision")
        if len(set(record["references"])) < 3:
            issue("missing comparison references")
        if record["category"] == "C" and not record["demand_evidence"]:
            issue("missing documented workflow")
        if not record["evidence"] or not record.get("reviews") or not record.get("demo"):
            issue("missing artifact, demonstration or review")
        for path in record["evidence"] + record.get("reviews", []) + record["demand_evidence"]:
            if not artifact(path):
                issue("unreadable evidence file " + path)
        if record.get("demo") and not artifact(record["project_path"] + "/" + record["demo"]):
            issue("unreadable demonstration")
        reviewers = set(record.get("reviewers", []))
        if record["owner"] in reviewers or len(reviewers) < (3 if record["exploration"] else 1):
            issue("independent reviewer count")
    if closure and (counts["completed"] != 16 or counts["research"] < 4 or counts["demand"] < 4):
        problems.append("Batch delivery quotas are open")
    return counts, problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="require all slots and evidence")
    counts, problems = audit(parser.parse_args().release)
    print(json.dumps({"counts": counts, "errors": problems}, indent=2, ensure_ascii=False))
    raise SystemExit(bool(problems))
