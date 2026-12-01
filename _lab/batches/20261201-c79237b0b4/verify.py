"""Check the release manifest from any checkout containing this batch."""
from pathlib import Path
import json
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def validate(projects):
    assert len(projects) == 16
    assert {p["slot"] for p in projects} == {f"P{i:02}" for i in range(1, 17)}
    assert len({p["owner"] for p in projects}) == 16
    assert len({p["project_path"] for p in projects}) == 16
    for project in projects:
        directory = ROOT / project["project_path"]
        assert (directory / project["readme"]).is_file(), directory
        assert project["batch_id"] == BATCH.name
        assert project["claim"].startswith(BATCH.name + "/" + project["slot"] + "/")
        assert all((ROOT / path).is_file() for path in project["reviews"])
        assert len(project["reviews"]) >= (3 if project["slot"] <= "P04" else 1)
        assert project["evidence"] and all((directory / path).is_file() for path in project["evidence"])
        for command in project.get("verification", []):
            print(directory.name, *command, flush=True)
            subprocess.run(command, cwd=directory, check=True)


if __name__ == "__main__":
    data = [json.loads(p.read_text()) for p in sorted(ROOT.glob("*--c792--p*/project.json"))]
    try:
        validate(data)
    except AssertionError as exc:
        sys.exit(f"Batch manifest check failed ({len(data)}/16 discovered): {exc}")
    print(f"{len(data)} project manifests checked.")
