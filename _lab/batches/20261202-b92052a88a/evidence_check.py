"""Cross-check batch identities, review provenance and relative delivery links."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def internal_targets(file):
    # Only Markdown inline destinations. Fenced samples often describe user-created files.
    prose=re.sub(r"(?ms)^\s*```[^\n]*\n.*?^\s*```\s*$","",file.read_text())
    for target in re.findall(r"\]\(([^\s)]+)\)",prose):
        url=urlsplit(target.strip("<>"))
        if url.scheme or url.netloc or not url.path:
            continue
        yield file.parent/unquote(url.path)

def validate():
    plan=json.loads((HERE/"selection.json").read_text())
    versions=json.loads((HERE/"versions.json").read_text())
    rows=plan["projects"]
    assert [r["slot"] for r in rows] == [f"P{i:02d}" for i in range(1,17)]
    assert len(set(r["project_path"] for r in rows))==16
    by_slot={r["slot"]:r for r in versions["projects"]}
    errors=[]
    for p in rows:
        slot=p["slot"]; base=ROOT/p["project_path"]
        def check(ok, message):
            if not ok: errors.append(slot+" "+message)
        meta=json.loads((base/"project.json").read_text())
        check(meta.get("project_id")==p["project_id"] and meta.get("batch_id")==plan["batch"],"identity mismatch")
        check(len(p["refs"])>=3,"fewer than three references")
        for name in ("demo","review"):
            value=meta.get(name)
            check(isinstance(value,str) and (base/value).exists(),f"missing {name} entry: {value}")
        for name in ("README.md","verify.py"):
            check((base/name).is_file(),f"missing {name}")
        check(bool(meta.get("run")),"missing run command")
        receipt=by_slot[slot].get("version_commits",{})
        check("V1" in receipt and any(s in receipt for s in ("V3","V4","V5","V6","V7")),"missing reviewed code stages")
        proof=meta.get("reviewed_commit","")
        check(bool(re.fullmatch(r"[a-f0-9]{40}",proof)) and proof==receipt.get(meta.get("version")) and meta.get("version")!="V1","missing bound release revision")
        reviewers=meta.get("independent_reviewers",[])
        check(len(set(reviewers))>= (3 if p["exploratory"] else 1),"reviewer coverage")
        check(p["owner"] not in reviewers,"author counted as reviewer")
        for reviewer in reviewers:
            label=reviewer.rsplit("/",1)[-1]
            initial=base/"reviews"/f"{label}-V1.md"
            final=base/"reviews"/f"{label}-{meta.get('version')}.md"
            check(initial.is_file() and final.is_file() and proof in final.read_text(),f"review evidence for {reviewer}")
        for file in [base/"README.md"] + ([base/meta["review"]] if isinstance(meta.get("review"),str) else []):
            if not file.is_file():continue
            for target in internal_targets(file):
                check(target.exists(),f"{file.name}: missing link {target.name}")
    for target in internal_targets(HERE/"report.md"):
        if not target.exists():
            errors.append("Broken gallery target: "+str(target))
    return errors

if __name__=="__main__":
    problems=validate()
    print("\n".join(problems) if problems else "16 project identities, version receipts, review counts and delivery paths verified")
    raise SystemExit(int(bool(problems)))
