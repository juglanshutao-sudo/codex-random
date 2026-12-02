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
    if closure:
        runs = json.loads((BATCH / "verification.json").read_text())
        receipt = json.loads((BATCH / "reviewed-main.json").read_text())
        verified = {r["slot"]: r for r in runs}
        saved = {r["slot"]: r for r in receipt["projects"]}
        if len(runs) != 16 or len(saved) != 16:
            problems.append("Expected 16 release tests and remote confirmations")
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
        if not record.get("run") or not artifact(record["project_path"] + "/" + record.get("comparison_document", "")):
            issue("missing documented command or comparison")
        if record.get("preview") and not artifact(record["project_path"] + "/" + record["preview"]):
            issue("missing preview")
        if closure:
            run = verified.get(slot, {})
            remote = saved.get(slot, {})
            if (run.get("code_commit") != record["verified_code_commit"] or not run.get("checks")
                    or any(check["exit_code"] != 0 for check in run["checks"])):
                issue("missing or unsuccessful version-bound verification")
            if (remote.get("code_commit") != record["verified_code_commit"]
                    or remote.get("project_status") != "reviewed" or remote.get("tracked_files", 0) == 0
                    or receipt["delivery"] != record.get("verified_delivery_commit")):
                issue("missing remote confirmation of reviewed content")
            for report in record["reviews"]:
                if artifact(report) and record["verified_code_commit"][:7] not in (ROOT / report).read_text():
                    issue("missing signed revision in " + report)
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
