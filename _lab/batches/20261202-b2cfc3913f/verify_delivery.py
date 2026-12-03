"""Check the batch's project and evidence paths against the checked-out catalog.

Run from any directory with Python 3. Pass --final to require each author's
declared experience, all independent review receipts and the derived catalog.
Substantive research and experience judgments are documented by the reviewers.
"""
import argparse
import hashlib
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(final):
    selected = read(BATCH / "selection.json")
    expected = [f"P{i:02d}" for i in range(1, 17)]
    assert [p["slot"] for p in selected] == expected, "slot order changed"
    for field in ("path", "slug", "owner", "project_id"):
        assert len({p[field] for p in selected}) == 16, f"duplicate {field}"
    catalog = {r["path"]: r for r in read(ROOT / "_lab/catalog/projects.json")}
    audit = read(BATCH / "verification.json") if final else {}
    for p in selected:
        work = ROOT / p["path"]
        assert work.is_dir(), p["path"]
        assert len(p["refs"]) >= 3, p["slot"]
        if not final:
            continue
        info = read(work / "project.json")
        assert info["project_id"] == p["project_id"], p["slot"]
        assert info["batch_id"] == BATCH.name, p["slot"]
        assert info["category"] == p["category"], p["slot"]
        for key in ("run", "demo", "review"):
            assert isinstance(info[key], str) and info[key].strip(), (p["slot"], key)
        for file in ("README.md", info["demo"], info["review"]):
            assert (work / file).exists(), (p["slot"], file)
        entry = audit[p["slot"]]
        reviewers = entry["reviews"]
        assert len({r["reviewer"] for r in reviewers}) >= (3 if info.get("exploratory") else 1)
        for review in reviewers:
            assert review["reviewer"] != p["owner"]
            assert (ROOT / review["path"]).is_file(), review["path"]
        digest = hashlib.sha256((work / "project.json").read_bytes()).hexdigest()
        assert catalog[p["path"]]["source_sha256"] == digest, p["slot"]
    print(f"{len(selected)} slots checked" + (" including catalog and review paths" if final else ""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    verify(parser.parse_args().final)
