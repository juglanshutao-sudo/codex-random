"""Check local delivery records for this batch; the actual reviews remain in Markdown."""
import argparse
import hashlib
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent.name
ROOT = Path(__file__).resolve().parents[3]


def checked_path(project, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError(f"missing file reference in {project.name}")
    target = (project / relative).resolve()
    if not target.is_relative_to(project.resolve()) or not target.is_file():
        raise ValueError(f"missing project file {relative} in {project.name}")
    return target


def check(final):
    projects = []
    for path in sorted(ROOT.glob("*--a9f31e--p*/project.json")):
        record = json.loads(path.read_text())
        directory = path.parent
        slot = record["slot"]
        if (record["batch_id"] != BATCH or record["project_path"] != directory.name
                or record["project_id"] != f"{BATCH}-{slot}"):
            raise ValueError(f"record identity mismatch in {directory.name}")
        if final:
            for field in ("demo", "review", "iteration_record"):
                checked_path(directory, record[field])
            if not record["run"] or record["status"] != "完成":
                raise ValueError(f"{slot} lacks a release status or run instructions")
            reviewers = record["review_tasks"]
            if len(set(reviewers)) != len(reviewers) or record["owner_task"] in reviewers:
                raise ValueError(f"{slot} reviewer assignment conflicts")
            minimum = 3 if record.get("research") else 1
            if len(reviewers) < minimum:
                raise ValueError(f"{slot} has fewer than {minimum} reviewers")
            if record.get("research"):
                checked_path(directory, record["experiment"])
            if record.get("demand"):
                checked_path(directory, record["demand_evidence"])
            for relative, expected in record["verified_files"].items():
                if hashlib.sha256(checked_path(directory, relative).read_bytes()).hexdigest() != expected:
                    raise ValueError(f"{slot} verified artifact changed: {relative}")
        projects.append(record)
    slots = {p["slot"] for p in projects}
    if len(projects) != 16 or slots != {f"P{i:02}" for i in range(1, 17)}:
        raise ValueError("expected one record for each of P01 through P16")
    if len({p["claim_sequence"] for p in projects}) != 16:
        raise ValueError("duplicate registration sequence")
    research = sum(bool(p.get("research")) for p in projects)
    demand = sum(bool(p.get("demand")) for p in projects)
    if final and min(research, demand) < 4:
        raise ValueError(f"batch quota shortfall: research={research}, demand={demand}")
    return {"records": len(projects), "categories": sorted({p["category"] for p in projects}),
            "research": research, "demand": demand, "checked_release_evidence": final}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="require full release evidence and quota")
    print(json.dumps(check(parser.parse_args().final), ensure_ascii=False))
