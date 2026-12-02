"""Audit the batch manifest and its local evidence. Run from any directory."""
from argparse import ArgumentParser
from collections import Counter
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def project_file(directory, name):
    if not isinstance(name, str) or not name:
        return False
    target = (directory / name).resolve()
    return target.is_relative_to(directory.resolve()) and target.is_file()


def audit(frozen=False):
    slots = {f"P{i:02}" for i in range(1, 17)}
    seen = set()
    totals = Counter()
    errors = []
    for path in sorted(ROOT.glob("*--a83f6b--*/project.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        slot = data["slot"]
        if slot not in slots or slot in seen or data["project_id"] != f"{BATCH}-{slot}":
            errors.append(f"{path}: duplicate or unexpected identity {slot}")
        seen.add(slot)
        if data["batch_id"] != BATCH or data["path"] != path.parent.name:
            errors.append(f"{slot}: path or batch mismatch")
        totals[data["status"]] += 1
        if data.get("acceptance") != "passed":
            continue
        totals["accepted"] += 1
        research = bool(data["exploratory"])
        totals["exploratory"] += research
        totals["demand"] += bool(data.get("demand_evidence"))
        for field in ("source", "review", "demo"):
            if not project_file(path.parent, data.get(field)):
                errors.append(f"{slot}: missing file for {field}")
        if not data.get("run"):
            errors.append(f"{slot}: missing run command")
        reviewers = data.get("reviews", [])
        identities = {r["reviewer"] for r in reviewers if r.get("verdict") == "pass"}
        if data["owner"] in identities or len(identities) < (3 if research else 1):
            errors.append(f"{slot}: independent review count or ownership")
        if not all(d.get("revision") == data.get("version") for d in reviewers if d.get("verdict") == "pass"):
            errors.append(f"{slot}: final pass points to a different revision")
        if data.get("demand_evidence") and not project_file(path.parent, data["demand_evidence"]):
            errors.append(f"{slot}: demand evidence cannot be opened")
        for review in reviewers:
            if not project_file(path.parent, review.get("report")) or not review.get("revision"):
                errors.append(f"{slot}: unresolved report or revision")
            elif review["revision"] not in (path.parent / review["report"]).read_text(encoding="utf-8"):
                errors.append(f"{slot}: pinned revision absent from {review['report']}")
        if frozen:
            # Review archives and tracking metadata are attached after product freeze.
            prefix = path.parent.name
            comparison = subprocess.run(
                ["git", "diff", "--exit-code", "--name-only", data["version"], "--", prefix,
                 f":(exclude){prefix}/project.json", f":(exclude){prefix}/docs/reviews/**"],
                cwd=ROOT, text=True, capture_output=True,
            )
            if comparison.returncode:
                errors.append(f"{slot}: frozen tree check: {(comparison.stderr or comparison.stdout).strip()}")
        if research and not {"literature", "method", "replication"} <= {r["role"] for r in reviewers}:
            errors.append(f"{slot}: incomplete research review responsibilities")
    return sorted(slots - seen), totals, errors


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="also enforce final project and quota counts")
    parser.add_argument("--frozen", action="store_true", help="compare tracked product files to each reviewed commit; requires lab branch Git objects")
    options = parser.parse_args()
    missing, totals, errors = audit(options.frozen)
    if options.release and (totals["accepted"] != 16 or totals["exploratory"] < 4 or totals["demand"] < 4):
        errors.append("release project or quota counts are incomplete")
    print(json.dumps(dict(missing_metadata=missing, totals=dict(totals), errors=errors), ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors or missing))
