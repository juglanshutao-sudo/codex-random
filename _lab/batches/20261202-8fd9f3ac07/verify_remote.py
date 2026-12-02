"""Confirm that this batch's files, reviewed code, catalogue entries and claims agree in fetched Git refs."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

BATCH = Path(__file__).resolve().parent.name
ROOT = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def commit(ref):
    return git("rev-parse", f"{ref}^{{commit}}").decode().strip()


def blob(ref, path):
    return git("show", f"{ref}:{path}")


def tree(ref, path):
    return git("rev-parse", f"{ref}:{path}").decode().strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(expected, delivery, coordination, claim_status):
    baseline, saved, registry = map(commit, [expected, delivery, coordination])
    catalog = json.loads(blob(saved, "_lab/catalog/projects.json"))
    mine = {r["project_id"]: r for r in catalog if r.get("batch_id") == BATCH}
    require(len(mine) == 16, "Expected 16 catalogue rows")
    rows = []
    for n in range(1, 17):
        slot = f"P{n:02}"
        row = mine[f"{BATCH}-{slot}"]
        path = row["path"]
        content = blob(saved, f"{path}/project.json")
        record = json.loads(content)
        reviewed = record["verified_code_commit"]
        git("merge-base", "--is-ancestor", reviewed, saved)
        require(tree(baseline, path) == tree(saved, path), f"{slot} project trees differ")
        require(hashlib.sha256(content).hexdigest() == row["source_sha256"], f"{slot} stale catalogue")
        require(row["status"] == record["status"] and row["version"] == record["version"], f"{slot} catalogue state")
        claim = json.loads(blob(registry, f"registry/{BATCH}/{slot}.json"))
        for k in ("project_id", "claim_sequence", "project_path", "owner"):
            require(claim[k] == record[k], f"{slot} claim differs on {k}")
        if claim_status:
            require(claim["status"] == claim_status, f"{slot} coordination status {claim['status']}")
        paths = set(record["evidence"] + record["reviews"] + record["demand_evidence"])
        paths.update([f"{path}/{record['demo']}", f"{path}/README.md"])
        for item in paths:
            require(blob(saved, item) == blob(baseline, item), f"{slot} differs at {item}")
        # Documentation, supplementary recordings and status updates may follow the reviewed code.
        changed = git("diff", "--name-only", "-z", reviewed, saved, "--", path).decode().split("\0")
        for item in filter(None, changed):
            require(Path(item).suffix.lower() in {".md", ".mp3"} or item == f"{path}/project.json",
                    f"{slot} unreviewed code or evidence at {item}")
        files = git("ls-tree", "-r", "-z", saved, "--", path).split(b"\0")
        rows.append(dict(slot=slot, project=path, code_commit=reviewed, project_tree=tree(saved, path),
                         tracked_files=len(files)-1, checked_links=len(paths), claim_sequence=claim["claim_sequence"],
                         project_status=record["status"], coordination_status=claim["status"]))
    require(tree(saved, f"_lab/batches/{BATCH}") == tree(baseline, f"_lab/batches/{BATCH}"),
            "Batch documentation and reviews differ from the expected tree")
    return dict(batch=BATCH, expected=baseline, delivery=saved, coordination=registry, projects=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", default=f"lab/{BATCH}", help="the reviewed batch branch or a pinned commit")
    parser.add_argument("--delivery", default="origin/main")
    parser.add_argument("--coordination", default="origin/lab/coordination")
    parser.add_argument("--claim-status", help="require this status in the coordination records")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = verify(args.expected, args.delivery, args.coordination, args.claim_status)
    if args.output:
        args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"Verified {len(receipt['projects'])} project trees and catalogue entries at {receipt['delivery']}")
