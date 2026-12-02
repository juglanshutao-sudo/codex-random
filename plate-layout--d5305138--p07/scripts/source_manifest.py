"""Bind restored source and fixture bytes to a portable, checkable content digest."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(); parser.add_argument("--check",action="store_true"); args=parser.parse_args()
paths=set()
for pattern in ["plate_layout/*.py","tests/*.py","scripts/*.py","docs/**/*.md","examples/*.json","examples/*.csv"]:
    paths.update(ROOT.glob(pattern))
for name in ["README.md","LICENSE","pyproject.toml","requirements.txt","project.json",".gitignore"]: paths.add(ROOT/name)
files=[{"path":str(path.relative_to(ROOT)),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for path in sorted(paths)]
digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(",",":")).encode()).hexdigest()
manifest={"schema_version":1,"scope":"Source, tests, scripts, design/review docs and input fixtures; outputs and evidence excluded to avoid circular hashing","source_tree_sha256":digest,"files":files}
target=ROOT/"evidence/source-manifest.json"
if args.check:
    previous=json.loads(target.read_text())
    if previous!=manifest: raise SystemExit("Source manifest mismatch; compare changed files against the reviewed version.")
    print(f"Verified {len(files)} source/fixture files: {digest}")
else:
    target.write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"Recorded {len(files)} source/fixture files: {digest}")
