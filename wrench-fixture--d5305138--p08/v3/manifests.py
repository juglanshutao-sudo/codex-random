"""Stable source/artifact manifests; mutable handoff/review records are excluded."""
from pathlib import Path
import hashlib
import json
import shutil
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def source_paths(root):
    paths=[]
    for folder in ['wrench_fixture','tests','tools','v3']:
        paths.extend((root/folder).glob('*.py'))
    for folder in ['examples','v3/examples']:
        paths.extend((root/folder).glob('*.json'))
    for name in ['pyproject.toml','requirements.txt','LICENSE','v3/docs/design.md','v3/docs/references.md']:
        paths.append(root/name)
    return sorted(set(p.relative_to(root).as_posix() for p in paths if p.is_file()))


def entries(root,paths):
    return [{'path':name,'bytes':(root/name).stat().st_size,'sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()} for name in sorted(paths)]


def digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def run():
    sources=source_paths(ROOT);rows=entries(ROOT,sources)
    exclude=['project.json','README.md','docs/owner-report.md','docs/iterations.md','docs/reviews/**','v3/docs/results.md',
             'v3/docs/visual-check.md','v3/docs/ops-v3-001.md','execution logs','generated manifests themselves','historical evidence/*manifest.json']
    source={'schema_version':1,'version':'1.1.1','kind':'stable listed source and frozen input models',
        'owner_source_sha256':digest(rows),'excluded_mutable_records':exclude,'files':rows,
        'binding_note':'This is not a Git commit/tree. Root binds all final bytes and independent review separately.'}
    write(ROOT/'v3/source-manifest.json',source)
    artifact_paths=[]
    for folder in ['v3/demo','v3/evidence/study','v3/evidence/v1-regression','v3/evidence/installed-refine','v3/evidence/segment','v3/evidence/disabled_point','v3/evidence/outside_moment']:
        artifact_paths.extend(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in {'.json','.csv','.svg','.png','.md'})
    for name in ['study.json','study.csv','bad-scaling.json','bad-scaling-design.json','bad-scaling-replay.json','wrong-design-replay.json','tampered-certificate.json','tampered-replay.json']:
        artifact_paths.append('v3/evidence/'+name)
    repair='v3/evidence/ops-v3-001'
    for folder in ['green','render-green-200','render-green-subnormal','installed-tiny']:
        artifact_paths.extend(p.relative_to(ROOT).as_posix() for p in (ROOT/repair/folder).rglob('*') if p.is_file() and p.suffix in {'.json','.csv','.svg','.png'})
    artifact_paths.extend(p.relative_to(ROOT).as_posix() for p in (ROOT/repair).glob('tiny-cap-*.json'))
    art=entries(ROOT,sorted(set(artifact_paths)))
    write(ROOT/'v3/artifact-manifest.json',{'schema_version':1,'version':'1.1.1','kind':'fixed current output artifacts',
        'artifacts_sha256':digest(art),'owner_source_sha256':source['owner_source_sha256'],'files':art,
        'excluded':['reviews','project.json','owner reports','iteration/status records','runtime command logs','all manifest files'],
        'binding_note':'Rebuilding results intentionally changes this artifact snapshot; metadata/review updates do not. Full delivery bytes belong to Git tree.'})
    out=ROOT/'out';out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='manifest-probe-',dir=out) as temporary:
        probe=Path(temporary)
        for name in sources:
            destination=probe/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,destination)
        before=digest(entries(probe,source_paths(probe)))
        changed=[]
        for name in ['project.json','docs/owner-report.md','docs/iterations.md','docs/reviews/new-review.json','v3/docs/ops-v3-001.md','v3/source-manifest.json','v3/artifact-manifest.json']:
            p=probe/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('changed mutable record\n');changed.append(name)
        after=digest(entries(probe,source_paths(probe)))
        p=probe/'wrench_fixture/certified.py';p.write_bytes(p.read_bytes()+b'\n# actual mutation in isolated manifest probe\n')
        production_changed=digest(entries(probe,source_paths(probe)))
        if before!=after or before==production_changed:raise RuntimeError('manifest independence probe failed')
    result={'passed':True,'method':'real file mutations in an isolated temporary copy; no production metadata temporarily modified',
        'mutated_excluded_records':changed,'before':before,'after_metadata_changes':after,'after_production_change':production_changed,
        'metadata_invariant':True,'production_sensitive':True,'source_files':len(rows),'artifact_files':len(art)}
    write(ROOT/'v3/evidence/manifest-independence.json',result)
    print(json.dumps({'source_sha256':source['owner_source_sha256'],'source_files':len(rows),'artifact_files':len(art),'metadata_independence_passed':True},indent=2))


if __name__=='__main__':run()
