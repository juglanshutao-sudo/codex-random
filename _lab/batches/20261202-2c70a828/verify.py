"""Verify batch metadata, shipped artifacts, independent review links and catalog coverage."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH_ID = HERE.name


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def shipped_file(directory, relative):
    path = (directory / relative).resolve()
    if not path.is_relative_to(directory.resolve()) or not path.is_file():
        raise ValueError(f"Missing or external file: {directory.name}/{relative}")
    return path


def verify(catalog_path):
    proposals = read_json(HERE / "proposals.json")["candidates"]
    release = read_json(HERE / "release.json")
    stages = read_json(HERE / "stages.json")
    catalog = None
    if catalog_path is not None:
        catalog = {row["project_id"]: row for row in read_json(catalog_path) if row.get("batch_id") == BATCH_ID}
        assert len(catalog) == 16
    assert len(proposals) == len(release) == 16
    assert len({p["project_path"] for p in proposals}) == len({p["owner"] for p in proposals}) == 16
    totals = {"projects": 0, "research": 0, "demand": 0, "review_assignments": 0}
    for proposal in proposals:
        slot = proposal["slot"]
        item = release[slot]
        directory = ROOT / proposal["project_path"]
        metadata_path = shipped_file(directory, "project.json")
        metadata = read_json(metadata_path)
        assert metadata["project_id"] == proposal["project_id"] and metadata["batch_id"] == BATCH_ID, slot
        for field in ("title", "category", "version", "status", "run", "demo", "review"):
            assert metadata[field], (slot, field)
        shipped_file(directory, "README.md")
        shipped_file(directory, metadata["demo"])
        shipped_file(directory, metadata["review"])
        for path in item["evidence"]:
            shipped_file(directory, path)
        assert {"V0", "V1", "V2", "V3"} <= stages[slot].keys(), slot
        assert item["source_commit"] == stages[slot][item["stage"]]["commit"], slot
        shipped_file(directory, stages[slot]["V0"]["evidence"])
        research = item["research"]
        reviewers = [r["reviewer"] for r in item["reviews"]]
        assert len(set(reviewers)) == len(reviewers) and proposal["owner"] not in reviewers, slot
        assert len(reviewers) >= (3 if research else 1), slot
        for review in item["reviews"]:
            assert review["verdict"] == "accepted", slot
            assert review["baseline"] == item["source_commit"] and len(review["baseline"]) == 40, slot
            shipped_file(directory, review["report"])
        assert item["metadata_sha256"] == hashlib.sha256(metadata_path.read_bytes()).hexdigest(), slot
        if catalog is not None:
            row = catalog[metadata["project_id"]]
            assert row["source_sha256"] == item["metadata_sha256"] and row["path"] == proposal["project_path"], slot
        totals["projects"] += 1
        totals["research"] += bool(research)
        totals["demand"] += bool(item["demand"])
        totals["review_assignments"] += len(reviewers)
    assert totals["research"] >= 4 and totals["demand"] >= 4
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "_lab/catalog/projects.json")
    parser.add_argument("--bundle", action="store_true", help="check the standalone download without the global catalog")
    args = parser.parse_args()
    print(json.dumps(verify(None if args.bundle else args.catalog), ensure_ascii=False, indent=2))
