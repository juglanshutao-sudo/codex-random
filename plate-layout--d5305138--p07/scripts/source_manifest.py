"""Stable source-only binding. Historical V1 schema-1 manifest is never rewritten."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TECHNICAL_DOCS=("docs/design.md","docs/references.md","docs/v3-design.md",
                "docs/v3-validation-protocol.md","docs/v3-refinement-protocol.md","docs/v3-feasibility-probe.md","docs/format.md")
ROOT_FILES=("README.md","LICENSE","pyproject.toml","requirements.txt",".gitignore")


def build_manifest(root):
    paths=set()
    for pattern in ("plate_layout/*.py","tests/*.py","scripts/*.py","examples/*.json","examples/*.csv","examples/v3/*.json","examples/v3/*.csv"):
        paths.update(path for path in root.glob(pattern) if path.is_file())
    paths.update(root/name for name in (*TECHNICAL_DOCS,*ROOT_FILES) if (root/name).is_file())
    files=[{"path":str(path.relative_to(root)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for path in sorted(paths)]
    digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {"schema_version":2,"scope":"Explicit production source, tests, scripts, input fixtures and named technical docs; no review/status/evidence/output records",
            "policy":{"code_globs":["plate_layout/*.py","tests/*.py","scripts/*.py"],
                      "input_globs":["examples/*.json","examples/*.csv","examples/v3/*.json","examples/v3/*.csv"],
                      "technical_docs":list(TECHNICAL_DOCS),"root_files":list(ROOT_FILES),
                      "excluded_records":["docs/reviews/**","docs/owner-report*.md","docs/iterations.md","docs/visual-review*.md","project.json","evidence/**","examples/**/output-*/**","tmp/**"]},
            "source_tree_sha256":digest,"files":files}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--out",type=Path,help="Default: <root>/evidence/source-manifest-current.json")
    args=parser.parse_args(argv); root=args.root.resolve()
    target=args.out or root/"evidence/source-manifest-current.json"
    manifest=build_manifest(root)
    if target.exists() and json.loads(target.read_text()).get("schema_version")!=2:
        raise SystemExit("Historical manifest uses another frozen scope; leave it unchanged and choose a new --out path.")
    if args.check:
        if not target.exists() or json.loads(target.read_text())!=manifest:
            raise SystemExit("Source manifest mismatch; compare changed production files with the frozen version.")
        verb="Verified"
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(manifest,indent=2)+"\n"); verb="Recorded"
    print(f"{verb} {len(manifest['files'])} production source/fixture files: {manifest['source_tree_sha256']}")


if __name__=="__main__": main()
