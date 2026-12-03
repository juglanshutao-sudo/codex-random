"""Build the gallery manifest from the sixteen canonical project records."""
import argparse
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def build():
    entries = []
    for selected in json.loads((BATCH / "selection.json").read_text()):
        project = ROOT / selected["path"]
        meta = json.loads((project / "project.json").read_text())
        assert meta["batch_id"] == BATCH.name and meta["path"] == selected["path"]
        assert meta["slot"] == selected["slot"] and (project / meta["demo"]).is_file()
        for review in meta["review_reports"]:
            assert (BATCH / review["report"]).is_file()
        entry = {k: meta[k] for k in ("slot", "project_id", "owner", "category", "title", "path")}
        entry["title"] = meta["title"].split(" · ", 1)[0]
        entry.update(stage=meta["version"], reviewed_revision=meta["verified_code_commit"],
                     reviewed_tree=meta["reviewed_tree"], run=meta["run"], demo=meta["demo"],
                     summary=meta["delivery_summary"], limits=meta["limits"],
                     reviews=meta["review_reports"])
        entries.append(entry)
    assert len({p["slot"] for p in entries}) == len(entries) == 16
    return json.dumps(dict(batch_id=BATCH.name, mode="create_batch", projects=entries),
                      ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest = BATCH / "release.json"
    if args.check:
        if manifest.read_text() != build():
            parser.exit(1, "release.json differs from the canonical records\n")
    else:
        manifest.write_text(build())
