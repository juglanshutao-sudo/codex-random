"""Verify this batch's identities, checked revisions and delivered evidence in a Git checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from build_gallery import BATCH, HERE, ROOT, load_records, render


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(global_index=False):
    claims = {r["slot"]: r for r in json.loads((HERE / "registration.json").read_text())["projects"]}
    rows = load_records()
    require(len(rows) == len(claims) == 16, "Expected 16 unique claim and project records")
    owners = set()
    for row in rows:
        slot = row["slot"]
        claim = claims[slot]
        folder = ROOT / row["project"]
        manifest = json.loads((folder / "project.json").read_text())
        require(claim["project_path"] == row["project"] and claim["owner"] == manifest["owner"],
                f"{slot}: directory or owner differs from registration")
        require(manifest["project_id"] == f"{BATCH}-{slot}" and manifest["status"] == "completed",
                f"{slot}: identity or release status mismatch")
        owners.add(manifest["owner"])
        review_files = set(manifest["independent_reviews"])
        required = {"reviews/final.md"}
        if slot <= "P04":
            required.update("reviews/" + name + ".md" for name in ("literature", "method", "replication"))
        else:
            required.add("reviews/independent.md")
        require(required <= review_files, f"{slot}: review evidence missing")
        for link in {*review_files, *manifest["evidence"], manifest["demo"], manifest["review"], "README.md"}:
            file = (folder / link).resolve()
            require(file.is_relative_to(folder) and file.is_file(), f"{slot}: missing {link}")
        revision = manifest["validated_revision"]
        require(re.fullmatch("[0-9a-f]{40}", revision), f"{slot}: invalid validated revision")
        # Test that the program and inputs at this checkout still match the reviewed snapshot.
        paths = subprocess.check_output(["git", "-C", ROOT, "diff", "--name-only", revision,
                                         "HEAD", "--", row["project"]], text=True).splitlines()
        for name in paths:
            local = Path(name).relative_to(row["project"])
            allowed = (local.name in {"project.json", "README.md", ".gitignore"}
                       or local.parts[0] == "reviews"
                       or (local.suffix == ".pyc" and not (ROOT / name).exists()))
            require(allowed, f"{slot}: changed since independent verification: {local}")
    require(len(owners) == 16, "Expected 16 distinct project owners")
    for path, expected in render(rows).items():
        require((HERE / path).read_text() == expected, f"Stale gallery: {path}")
    if global_index:
        index = json.loads((ROOT / "_lab/catalog/projects.json").read_text())
        by_id = {r["project_id"]: r for r in index if r.get("batch_id") == BATCH}
        require(len(by_id) == 16, "Shared index omits a batch project")
        for row in rows:
            record = by_id[f"{BATCH}-{row['slot']}"]
            source = ROOT / row["source"]
            require(record["path"] == row["project"] and record["source_sha256"]
                    == hashlib.sha256(source.read_bytes()).hexdigest(), f"Stale shared entry: {source}")
    print(f"{len(rows)} projects, {len(owners)} owners, all reviewed revisions and evidence verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--global-index", action="store_true", help="also check integrated shared records")
    verify(parser.parse_args().global_index)
