import datetime,hashlib,importlib.util,json,sys
from pathlib import Path
root=Path("/workspace/scratch/d530513807aa/codex-random");spec=importlib.util.spec_from_file_location("manifest",root/"_lab/batches/20261202-d5305138/source_manifest.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);commit="eb665a5eafc64770f460865916af62aa43357839";project=sys.argv[1];label=sys.argv[2] if len(sys.argv)>2 else "initial";result=m.manifest(commit,project);mismatches=[];actualrows=[]
for row in result["files"]:
 p=root/project/row["path"];actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None;mode="100755" if p.is_file() and p.stat().st_mode&0o111 else "100644";size=p.stat().st_size if p.is_file() else 0;actualrows.append({"path":row["path"],"mode":mode,"sha256":actual,"bytes":size})
 if actual!=row["sha256"] or mode!=row["mode"]:mismatches.append({"path":row["path"],"expected":row,"actual":actualrows[-1]})
expected={r["path"] for r in result["files"]};extra=[]
for p in (root/project).rglob("*"):
 if not p.is_file():continue
 rel=p.relative_to(root/project);s=str(rel)
 if s in expected or s in m.BOOKKEEPING or s.startswith("docs/reviews/") or any(x in rel.parts for x in ("__pycache__",".pytest_cache")) or s.endswith(".pyc"):continue
 extra.append(s)
canonical=json.dumps(actualrows,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode();actualhash=hashlib.sha256(canonical).hexdigest();e=root/project/"docs/reviews/research-b-v3-evidence";e.mkdir(parents=True,exist_ok=True);(e/"source-manifest.json").write_text(json.dumps(result,indent=2)+"\n");summary={"checked_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"commit":commit,"project":project,"project_tree":result["project_tree"],"source_sha256":result["source_sha256"],"workspace_canonical_sha256":actualhash,"file_count":len(result["files"]),"workspace_mismatches":mismatches,"untracked_production_files":extra};(e/(label+"-source-check.json")).write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary,indent=2));sys.exit(bool(mismatches or extra or actualhash!=result["source_sha256"]))
