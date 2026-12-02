"""Check the evidence links and role assignments for this batch (standard library)."""
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
BATCH_ID = BATCH.name


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def artifact(directory, value):
    path = (directory / value).resolve()
    if not path.is_relative_to(directory) or not path.is_file():
        raise ValueError(f"Missing or misplaced artifact: {path}")
    return path


def verify():
    selection = read(BATCH / "selection.json")
    selected = selection["selected"]
    expected = {f"P{i:02}" for i in range(1, 17)}
    assert {row["slot"] for row in selected} == expected and len(selected) == 16
    assert len({row["path"] for row in selected}) == 16
    assert len(selection["alternates"]) >= 6
    research = 0
    demand = 0
    assignments = 0
    for row in selected:
        slot = row["slot"]
        directory = ROOT / row["path"]
        meta = read(directory / "project.json")
        assert meta["project_id"] == f"{BATCH_ID}-{slot}" and meta["batch_id"] == BATCH_ID
        assert meta["category"] == row["category"] and meta["path"] == directory.name
        assert meta["owner"] == f"/root/{slot.lower()}"
        for key in ("entrypoint", "review", "demo"):
            artifact(directory, meta[key])
        artifact(directory, "README.md")
        assurance = meta["assurance"]
        reviewers = assurance["reviewers"]
        roles = {r["role"] for r in reviewers}
        if assurance["exploratory"]:
            research += 1
            assert {"literature", "methods", "replication"} <= roles
            assert len({r["agent"] for r in reviewers if r["role"] in {"literature", "methods", "replication"}}) >= 3
        else:
            assert "acceptance" in roles
        for reviewer in reviewers:
            assert reviewer["agent"] != meta["owner"] and reviewer["agent"].startswith("/root/")
            artifact(directory, reviewer["report"])
        for link in assurance["verification"]:
            artifact(directory, link)
        if assurance["demand_counted"]:
            assert assurance["demand_source"].startswith("https://")
            demand += 1
        assert assurance["decision"] == "accepted"
        assignments += len(reviewers)
        print(f"{slot} {meta['name']} — {', '.join(sorted(roles))}")
    assert research >= 4 and demand >= 4
    print(f"{len(selected)} accepted projects, {research} research, {demand} demand-backed, "
          f"{assignments} documented review assignments.")


if __name__ == "__main__":
    verify()
