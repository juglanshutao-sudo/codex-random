"""Final C audit: immutable manifest, working bytes/modes, root remote mapping.

Writes only the four permitted C review subtrees; never mutates Git/production.
"""
from pathlib import Path
import json,hashlib,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
batch=ROOT/'_lab/batches/20261202-d5305138'
spec=importlib.util.spec_from_file_location('c_binding_helper',batch/'source_manifest.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
remote_path=batch/'research-remote-recovery-binding.json'
remote=json.loads(remote_path.read_text())
projects=['bridge-ratio--d5305138--p01','sqrt-observer--d5305138--p02','constraint-rig--d5305138--p03','singularity-route--d5305138--p04']
results=[]
for project in projects:
    folder=ROOT/project
    evidence=folder/'docs/reviews/research-c-v3-evidence'
    initial=json.loads((evidence/'source-manifest.json').read_text())
    immutable=helper.manifest(initial['commit'],project)
    assert immutable==initial
    rows=[]
    for row in immutable['files']:
        path=folder/row['path']; data=path.read_bytes()
        actual={'path':row['path'],'mode':'100755' if path.stat().st_mode&0o111 else '100644','sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
        assert actual==row,(project,row['path'])
        rows.append(actual)
    frozen={r['path'] for r in rows}
    actual={str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and '.pytest_cache' not in p.parts}
    excluded={'project.json','docs/owner-report.md','docs/iterations.md'}
    extra=sorted(p for p in actual-frozen if p not in excluded and not p.startswith('docs/reviews/'))
    assert not extra,(project,extra)
    calculated=hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    assert calculated==immutable['source_sha256']
    remote_row=next(r for r in remote['projects'] if r['project']==project)
    assert remote_row['source_sha256']==calculated and remote_row['file_count']==len(rows)
    equivalence={'remote_equivalent_commit':remote['remote_commit'],'remote_project_tree':remote_row['project_tree'],
                 'source_sha256':calculated,'canonical_files':len(rows),'source_equivalent':True,
                 'provenance':'Parent /root remote committed-production integrity check, independently read and matched by C; this is source-equivalence evidence, not C claiming a separate remote fetch or review-file publication.',
                 'root_record':str(remote_path.relative_to(ROOT)),'root_record_sha256':hashlib.sha256(remote_path.read_bytes()).hexdigest()}
    (evidence/'remote-source-equivalence.json').write_text(json.dumps(equivalence,indent=2)+'\n')
    result={'project':project,'immutable_commit':immutable['commit'],'immutable_tree':immutable['project_tree'],
            'working_source_sha256':calculated,'all_bytes_modes_sizes_match':True,'unexpected_production_files':extra,
            'file_count':len(rows),'remote_equivalence':equivalence,'files':rows}
    (evidence/'end-of-review-source-check.json').write_text(json.dumps(result,indent=2)+'\n')
    reportpath=folder/'docs/reviews/research-c-v3.json'; report=json.loads(reportpath.read_text())
    report['remote_source_equivalence']=equivalence
    report['final_binding_audit']='research-c-v3-evidence/end-of-review-source-check.json'
    reportpath.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    md=folder/'docs/reviews/research-c-v3.md'
    section='\n## Remote source-equivalent mapping and final audit\n\n'
    section+=f"The parent root's committed-production integrity record identifies remote commit `{remote['remote_commit']}` and remote project tree `{remote_row['project_tree']}`. I actually read that record and matched its canonical hash and {len(rows)}-file count to my immutable local review binding. This is canonical production-source equivalence, not an assertion that every excluded bookkeeping/review byte or project tree is identical. It does not alter the original reviewed commit/tree. I did not independently fetch the remote object in this C review or claim that these C review files themselves were already pushed.\n\n"
    section+='The final `complete-binding-audit.py` re-read the immutable Git manifest and checked **every current production file byte, size and executable mode**, recomputed the canonical hash, and checked for unexpected non-review production files (ignoring generated Python caches). All four projects match. Exact per-file results and the root-record hash are saved in `research-c-v3-evidence/end-of-review-source-check.json` and `remote-source-equivalence.json`.\n'
    if '## Remote source-equivalent mapping and final audit' not in md.read_text(): md.write_text(md.read_text()+section)
    results.append({k:v for k,v in result.items() if k!='files'})
print(json.dumps(results,indent=2))
