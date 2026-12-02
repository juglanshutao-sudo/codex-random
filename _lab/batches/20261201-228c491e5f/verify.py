"""Check this batch's registered identities, release records, and local evidence links."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def inspect(require_all):
    receipt = json.loads((HERE / "registration.json").read_text())
    records = receipt["records"]
    expected = [f"P{i:02}" for i in range(1, 17)]
    if [r["slot"] for r in records] != expected:
        raise ValueError("Registration must contain all sixteen ordered slots")
    for field in ("claim_sequence", "project_path", "claim_event_id"):
        if len({r[field] for r in records}) != len(records):
            raise ValueError(f"Repeated registration {field}")
    passed = []
    for r in records:
        directory = ROOT / r["project_path"]
        record = directory / "project.json"
        if not record.exists() and not require_all:
            continue
        meta = json.loads(record.read_text())
        if meta.get("batch_id") != HERE.name or meta.get("slot") != r["slot"]:
            raise ValueError(f"Identity mismatch in {record}")
        if not meta.get("research_validated"):
            if require_all:
                raise ValueError(f"{r['slot']} still under development or review")
            continue
        if not (directory / "README.md").is_file():
            raise ValueError(f"{r['slot']} missing entry guide")
        for key in ("demo", "review"):
            path = (directory / meta[key]).resolve()
            if not path.is_relative_to(directory.resolve()) or not path.is_file():
                raise ValueError(f"Missing {key} for {r['slot']}: {path}")
        required = 3 if meta["exploratory"] else 1
        if len(set(meta.get("independent_reviewers", []))) < required:
            raise ValueError(f"Independent roles missing for {r['slot']}")
        if meta["owner_agent"] in meta["independent_reviewers"]:
            raise ValueError(f"Self-review in {r['slot']}")
        passed.append(meta)
    research = sum(m["exploratory"] for m in passed)
    demand = sum(m["demand_driven"] for m in passed)
    if require_all and (len(passed) != 16 or research < 4 or demand < 4):
        raise ValueError("Unfulfilled batch requirements")
    print(f"16 registered, {len(passed)} validated, {research} research, {demand} demand-backed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="require the complete batch")
    inspect(parser.parse_args().release)
