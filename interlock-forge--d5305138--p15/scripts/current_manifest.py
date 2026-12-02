"""Bind current stable source/artifacts without hashing review/status cycles.

The V1 source-manifest is historical and is never rewritten by this script.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import write_json
from interlock_forge.search import canonical_json

MANIFEST=ROOT/'evidence'/'current-manifest.json'
EXCLUDED={'evidence/current-manifest.json','evidence/source-manifest.json','evidence/v3/current-manifest-verification.json'}
SOURCE_DOCS=('docs/design.md','docs/design-v3.md','docs/format.md','docs/checkpoint-format.md','docs/references.md')
MUTABLE_METADATA=('README.md','project.json','docs/owner-report.md','docs/iterations.md','docs/visual-review.md','docs/visual-review-v3.md','docs/reviews/')


def record(path):
    raw=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def canonical_digest(value):return hashlib.sha256(canonical_json(value)).hexdigest()
def source_paths():
    fixed=[ROOT/p for p in ('LICENSE','pyproject.toml','.gitignore',*SOURCE_DOCS)]
    dynamic=[p for directory in ('interlock_forge','tests','scripts') for p in (ROOT/directory).rglob('*') if p.is_file() and p.suffix in ('.py','.cpp','.json') and '__pycache__' not in p.parts]
    return sorted(set(fixed+dynamic))
def artifact_paths():
    return sorted(p for directory in ('examples','media','evidence') for p in (ROOT/directory).rglob('*') if p.is_file() and str(p.relative_to(ROOT)) not in EXCLUDED and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.tmp','.lock') and not any(part.startswith('.') for part in p.relative_to(ROOT).parts))


def create():
    binding=json.loads((ROOT/'evidence/v3/history-binding.json').read_text());historical=record(ROOT/'evidence/source-manifest.json')
    # The separately frozen binding supplies the original checksum, not a value
    # invented from a newly rewritten historical manifest.
    expected=binding.get('historical_manifest_sha256') or binding.get('sha256')
    if expected is not None and historical['sha256']!=expected:raise ValueError('historical V1 manifest changed')
    recovery=json.loads((ROOT/'evidence/v3/recovery2-artifacts.json').read_text());fresh=[]
    for item in recovery['fresh_rerenders']:
        current=record(ROOT/item['path'])
        if current['sha256']!=item['sha256']:raise ValueError('recovered hero changed after its recorded fresh rerender: '+item['path'])
        fresh.append({**current,'previous_v1_sha256':item['previous_sha256'],'byte_identical_to_v1':False,'provenance':'actual second-recovery Blender rerender; root and owner separately viewed'})
    sources=[record(p) for p in source_paths()];artifacts=[record(p) for p in artifact_paths()]
    result={'schema':1,'version':__version__,'binding_kind':'current stable source and actual retained artifacts; no self/review/status cycle','stable_source_sha256':canonical_digest(sources),'stable_source_files':sources,'current_artifacts_sha256':canonical_digest(artifacts),'current_artifacts':artifacts,'bound_path_scope':'source inventory must remain exact; artifact rows freeze the captured paths; later added artifacts are reported as unbound, so new reviewer evidence cannot create a digest cycle','historical_v1_manifest':{**historical,'meaning':'unchanged historical 1.0.1 handoff; not a claim that all current files still match it'},'second_recovery_fresh_heroes':fresh,'provenance_scope':{'examples_and_original_media':'retained V1 authored recipes/outputs, including 28 exactly restored missing artifacts; three fresh heroes listed separately','original_posters':'retained original composites; not claimed to have been recomposited from the three fresh hero PNGs','evidence_before_v3':'retained historical V1 owner evidence, not newly rerun independent-review raw logs','evidence_v3':'actual V3 owner experiments, retained failures, recovery record copies and current package/media','independent_review':'pending current independent full revalidation; historical creative-v1 reports excluded from this digest'},'excluded_mutable_metadata':list(MUTABLE_METADATA),'excluded_to_avoid_self_reference':sorted(EXCLUDED),'digest_algorithm':'SHA-256 of canonical JSON rows ordered by relative path; each row separately binds complete file bytes','integrity_boundary':'local byte integrity, not an authenticated release signature or an independent review verdict'}
    write_json(MANIFEST,result);print(json.dumps({'source_files':len(sources),'artifacts':len(artifacts),'stable_source_sha256':result['stable_source_sha256'],'current_artifacts_sha256':result['current_artifacts_sha256']},indent=2))


def verify():
    manifest=json.loads(MANIFEST.read_text());errors=[]
    groups=(('stable_source_files','stable_source_sha256',source_paths()),('current_artifacts','current_artifacts_sha256',artifact_paths()))
    counts={};additional=[]
    for rows_key,digest_key,paths in groups:
        rows=manifest[rows_key];expected_paths=[str(p.relative_to(ROOT)) for p in paths]
        if rows_key=='stable_source_files' and [r['path'] for r in rows]!=expected_paths:errors.append(rows_key+': path inventory changed')
        if rows_key=='current_artifacts':additional=sorted(set(expected_paths)-{r['path'] for r in rows})
        if canonical_digest(rows)!=manifest[digest_key]:errors.append(rows_key+': aggregate digest mismatch')
        for row in rows:
            path=ROOT/row['path']
            if not path.is_file() or record(path)!=row:errors.append(row['path']+': missing or changed')
        counts[rows_key]=len(rows)
    historical=manifest['historical_v1_manifest'];actual=record(ROOT/historical['path'])
    if any(actual[k]!=historical[k] for k in ('path','bytes','sha256')):errors.append('historical V1 manifest changed')
    for row in manifest['second_recovery_fresh_heroes']:
        if record(ROOT/row['path'])['sha256']!=row['sha256']:errors.append(row['path']+': fresh hero binding mismatch')
    result={'version':__version__,'valid':not errors,'errors':errors,**counts,'unbound_additional_artifacts':additional,'stable_source_sha256':manifest['stable_source_sha256'],'current_artifacts_sha256':manifest['current_artifacts_sha256'],'verification_scope':'byte/inventory binding only; no independent creative or manufacturing verdict'}
    write_json(ROOT/'evidence/v3/current-manifest-verification.json',result);print(json.dumps(result,indent=2))
    return 0 if not errors else 1


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('create','verify'));args=parser.parse_args()
    if args.action=='create':create();return 0
    return verify()


if __name__=='__main__':raise SystemExit(main())
