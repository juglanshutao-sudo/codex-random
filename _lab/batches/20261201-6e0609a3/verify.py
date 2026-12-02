"""Verify this batch's project and evidence index from any working directory."""
import json
import re
from pathlib import Path
import sys


BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def verify(records):
    issues = []
    slots = set()
    qualified_research = qualified_demand = 0
    for path, row in records:
        slot = row.get("slot")
        if slot in slots or not slot:
            issues.append(f"{path}: missing or repeated slot {slot}")
        slots.add(slot)
        if row.get("project_id") != f"{BATCH.name}-{slot}":
            issues.append(f"{path}: incorrect project identity")
        if row.get("project_path") != path.name:
            issues.append(f"{path}: incorrect project path")
        for field in ("version", "status", "core_mechanism", "run"):
            if not row.get(field):
                issues.append(f"{path}: missing {field}")
        for target in ["README.md", row.get("review"), row.get("demo"), *row.get("evidence", [])]:
            relative = Path(target or "/")
            if relative.is_absolute() or ".." in relative.parts or not (path / relative).is_file():
                issues.append(f"{path}: missing or invalid evidence path {target!r}")
        if not re.fullmatch(r"V(?:[3-9]|[1-9][0-9]+)", row.get("version", "")):
            issues.append(f"{path}: required iteration has not been reached")
        for field in ("v1_commit", "reviewed_commit"):
            if not re.fullmatch(r"[a-f0-9]{40}", row.get(field, "")):
                issues.append(f"{path}: missing frozen revision {field}")
        research = row.get("exploratory", False)
        reviewers = row.get("independent_reviewers", [])
        if len(set(reviewers)) < (3 if research else 1) or row.get("owner") in reviewers:
            issues.append(f"{path}: insufficient independent reviewer identities")
        for reviewer in reviewers:
            identity = reviewer.removeprefix("/root/review_")
            report = path / "docs" / "reviews" / (("game" if identity == "games" else identity) + "-final.md")
            if (not report.is_file() or reviewer not in report.read_text() or
                    row.get("reviewed_commit", "missing")[:7] not in report.read_text()):
                issues.append(f"{path}: signed final review does not identify {reviewer} and its frozen code")
        if row.get("accepted") is not True:
            issues.append(f"{path}: outstanding acceptance")
        else:
            qualified_research += int(research)
            qualified_demand += int(bool(row.get("demand_evidence")))
    expected = {f"P{i:02d}" for i in range(1, 17)}
    if slots != expected:
        issues.append(f"slot mismatch: missing {sorted(expected-slots)}, extra {sorted(map(str, slots-expected))}")
    if qualified_research < 4 or qualified_demand < 4:
        issues.append(f"qualified research {qualified_research}, qualified demand {qualified_demand}")
    return issues


def main():
    records = []
    for path in sorted(ROOT.glob("*--6e0609a3--p*/project.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        records.append((path.parent, row))
    issues = verify(records)
    for issue in issues:
        print(issue)
    print(f"{len(records)} project records, {len(issues)} unresolved index checks")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
