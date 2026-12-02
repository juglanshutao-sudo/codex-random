"""Check delivery metadata, review attribution, artifact paths and saved Git versions."""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESEARCH_ROLES = {"sources", "method", "reproduction"}

def git(*args):
    result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Git check failed: " + " ".join(args))
    return result.stdout.strip()

def artifact(project, rel):
    part = PurePosixPath(rel)
    if part.is_absolute() or ".." in part.parts:
        raise ValueError(f"invalid project-relative path {rel}")
    if not (project / part).exists():
        raise ValueError(f"missing artifact {rel}")

def check_project(d, project, complete, remote_ref):
    if ROOT / d["project_path"] != project:
        raise ValueError("manifest path differs from project directory")
    if d["project_id"] != f"{HERE.name}-{d['slot']}":
        raise ValueError("project identity mismatch")
    for key in ("instructions","evidence_path","demo","review_path"):
        if key in d: artifact(project, d[key])
    if complete and d["status"] != "delivered":
        raise ValueError(f"status {d['status']}")
    if d["status"] not in {"verified","delivered"}:
        return
    released = d["source_commit"]
    relative = d["project_path"]
    git("cat-file", "-e", f"{released}:{relative}")
    if remote_ref:
        git("merge-base", "--is-ancestor", released, remote_ref)
    for key in ("instructions","evidence_path","review_path"):
        artifact(project,d[key])
    records = d["reviews"]
    if len(d["references"]) < 3:
        raise ValueError("fewer than three comparison sources")
    reviewers, roles = set(), set()
    for record in records:
        who = record["reviewer"]
        if who == d["owner"]: raise ValueError("author signed an independent review")
        reviewers.add(who)
        roles.add(record["role"])
        artifact(project, record["report"])
        git("cat-file", "-e", record["code_commit"]+":"+relative)
        text = (project / record["report"]).read_text()
        if who not in text or record["code_commit"] not in text:
            raise ValueError("initial review attribution or source differs from the report")
    if d["exploratory"]:
        if len(reviewers)<3 or not RESEARCH_ROLES <= roles:
            raise ValueError("missing distinct research review responsibilities")
    elif not reviewers:
        raise ValueError("missing ordinary independent review")
    recheck = d["final_recheck"]
    if recheck["reviewer"] == d["owner"] or recheck["code_commit"] != released:
        raise ValueError("final recheck must identify independent reviewer and release code")
    artifact(project,recheck["report"])
    report = (project / recheck["report"]).read_text()
    if released not in report or recheck["reviewer"] not in report:
        raise ValueError("final report differs from named reviewer or release code")
    if complete:
        # Compare Git objects for the whole directory, including receipts and reports.
        local_tree = git("rev-parse", "HEAD:" + relative)
        remote_tree = git("rev-parse", remote_ref + ":" + relative)
        if local_tree != remote_tree:
            raise ValueError("local and remote project trees differ")
    changed=git("diff","--name-only",released,remote_ref or "HEAD","--",relative)
    ignored=(relative+"/reviews/",)
    bad=[p for p in changed.splitlines() if p!=relative+"/project.json" and not p.startswith(ignored)]
    if bad: raise ValueError("changed since tested revision: "+", ".join(bad))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complete",action="store_true",help="require all 16 remote-verified deliveries and both quotas")
    parser.add_argument("--remote-ref",help="already fetched delivery ref, for example origin/main")
    args=parser.parse_args()
    if args.complete and not args.remote_ref:
        parser.error("--complete requires an explicitly fetched --remote-ref")
    records, errors = [], []
    for file in sorted((ROOT/"projects").glob("*/project.json")):
        d=json.loads(file.read_text())
        if d.get("batch_id") != HERE.name: continue
        records.append(d)
        try: check_project(d,file.parent,args.complete,args.remote_ref)
        except (ValueError,KeyError) as exc: errors.append(f"{d['slot']}: {exc}")
    if sorted(d["slot"] for d in records) != [f"P{i:02}" for i in range(1,17)]:
        errors.append("missing or duplicate slots")
    if len({d["owner"] for d in records})!=16: errors.append("missing distinct project owners")
    delivered=[d for d in records if d["status"]=="delivered"]
    needs=sum(bool(d.get("demand_evidence")) for d in delivered)
    research=sum(d["exploratory"] for d in delivered)
    if args.complete and min(needs,research)<4: errors.append("quota evidence incomplete")
    print(json.dumps(dict(states=Counter(d["status"] for d in records), delivered=len(delivered),
                          demand=needs, research=research, problems=errors),ensure_ascii=False,indent=2))
    return int(bool(errors))

if __name__=="__main__":
    sys.exit(main())
