"""Check this batch's saved source revisions, review decisions and sampled runs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

BATCH = Path(__file__).resolve().parent
REPO = BATCH.parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args], text=True).strip()


def verify(check_catalog):
    projects = read(BATCH / "versions.json")
    slots = [f"P{number:02d}" for number in range(1, 17)]
    assert sorted(projects) == slots
    assert len({record["project_id"] for record in projects.values()}) == 16
    catalog = {}
    if check_catalog:
        catalog = {row["path"]: row for row in read(REPO / "_lab/catalog/projects.json")}
    reviews = 0
    for slot in slots:
        record = projects[slot]
        project = REPO / record["project_path"]
        metadata = read(project / "project.json")
        accepted = record["acceptance"]
        version = record["versions"][-1]
        commit, tree = version["commit"], version["project_tree"]
        assert version["stage"] == metadata["version"]
        assert commit == accepted["verified_code_commit"] == metadata["verified_code_commit"]
        assert tree == accepted["verified_project_tree"] == metadata["verified_tree"]
        assert record["project_id"] == metadata["project_id"]
        assert record["owner"].endswith("/" + slot.lower())
        assert git("rev-parse", f"{commit}:{project.name}") == tree
        assert (project / metadata["demo"]).is_file()
        review_dir = (project / metadata["review"]).resolve()
        assert review_dir == BATCH / "reviews" / slot
        roles = ({"final-sources.md", "final-methods.md", "final-repro.md"}
                 if slot in slots[:4] else {"final.md"})
        assert set(accepted["decision_reports"]) == roles
        for name in roles:
            report = (review_dir / name).read_text(encoding="utf-8")
            assert commit[:8] in report or tree[:8] in report, (slot, name)
        reviews += len(roles)
        run = read(BATCH / "checks" / slot / (commit[:12] + ".json"))
        assert run["commit"] == commit and run["tree"] == tree and run["exit_code"] == 0
        if check_catalog:
            row = catalog[project.name]
            assert row["project_id"] == metadata["project_id"]
            assert row["demo"] == metadata["demo"] and row["review"] == metadata["review"]
            digest = hashlib.sha256((project / "project.json").read_bytes()).hexdigest()
            assert row["source_sha256"] == digest
        print(slot, version["stage"], commit[:12], "OK")
    print(f"{len(slots)} saved projects, {reviews} final review responsibilities")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", action="store_true",
                        help="also check the shared generated catalog on the integration branch")
    verify(parser.parse_args().catalog)
