"""Check the batch manifest and file links, leaving product-specific tests to each project."""
import argparse
import json
from pathlib import Path

BATCH = "20261202-48b7b984"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def local_file(directory, relative):
    if not isinstance(relative, str):
        return False
    file = (directory / relative).resolve()
    return file.is_relative_to(directory.resolve()) and file.is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", action="store_true", help="also check the repository-wide published catalogue")
    args = parser.parse_args()
    choices = json.loads((HERE / "candidates.json").read_text())["selected"]
    assert [c["slot"] for c in choices] == [f"P{i:02d}" for i in range(1, 17)]
    assert len({c["path"] for c in choices}) == 16
    catalog = {}
    if args.catalog:
        catalog = {row["path"]: row for row in json.loads((ROOT / "_lab/catalog/projects.json").read_text())}
    problems = []
    for c in choices:
        directory = ROOT / c["path"]
        missing = []
        try:
            meta = json.loads((directory / "project.json").read_text())
        except (OSError, ValueError) as exc:
            problems.append(f"{c['slot']} {exc}")
            continue
        if meta.get("project_id") != c["project_id"] or meta.get("batch_id") != BATCH:
            missing.append("identity")
        if not local_file(directory, "README.md") or not meta.get("run"):
            missing.append("run instructions")
        for key in ["review", "demo"]:
            if not local_file(directory, meta.get(key)):
                missing.append(key)
        if args.catalog and catalog.get(c["path"], {}).get("project_id") != c["project_id"]:
            missing.append("catalogue")
        if missing:
            problems.append(f"{c['slot']} {', '.join(missing)}")
        else:
            print(f"{c['slot']} {c['path']}  {meta['demo']}")
    if problems:
        raise SystemExit("\n".join(problems))
    print("16 unique identities, run instructions and local demo/review files verified.")


if __name__ == "__main__":
    main()
