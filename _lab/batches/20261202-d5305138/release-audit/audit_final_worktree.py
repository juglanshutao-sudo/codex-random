#!/usr/bin/env python3
"""Historical exploratory working-tree harness, retained transparently.

This precheck did not complete: its unchanged-metadata assumption correctly
stopped when P08 gained a truthful original-reviewer closed_by field. It is not
the final gate. Run audit_final_review_freeze.py for the corrected, immutable
684161a9 audit with that exact metadata addition independently checked.
"""
import ast
import datetime
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=HERE/'pending-last-review'
OUT.mkdir(exist_ok=True)
BASE='95c8a6a93df8ccce39e3c556e40dfd35f6e82e46'
PRODUCTION='cb1977c644db69e08d3b51a6bfe82b93224fc299'
P13='shutterwatch--d5305138--p13'
P16='vorticity-triptych--d5305138--p16'
expected={
 P13+'/docs/reviews/creative-v3.json':'0af05b39a0ff81df41f62d2e02948e4f1edc2e89af4980f1c14bfdadc0ff7367',
 P13+'/docs/reviews/creative-v3.md':'a1bfab51a2495ff2c7273ff751a8e095a295715eddda26536b00c9362421dc4b',
 P16+'/docs/reviews/creative-v3.json':'0c744d02fb34d7e97a49970c5ef952294ba745967f8095485e88c5d4bd78a858',
 P16+'/docs/reviews/creative-v3.md':'9300f89c25d2c10bbfa45093e6e1df0a6bfd734b5976f4533aab3206ffcb30d9'}
def gitblob(c,path):return subprocess.check_output(['git','show',c+':'+path],cwd=ROOT)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads((ROOT/path).read_bytes())
def check_reports():
    for path,digest in expected.items():assert sha((ROOT/path).read_bytes())==digest,path
check_reports()
baseline=json.loads((HERE/'preflight-cb1977/source-manifests.json').read_text())
sources={p['project']:p for p in baseline}
source_checks=[]
for project in [P13,P16]:
    for f in sources[project]['files']:
        raw=(ROOT/project/f['path']).read_bytes()
        assert len(raw)==f['bytes'] and sha(raw)==f['sha256']
    source_checks.append({'project':project,'files':len(sources[project]['files']),
                          'source_sha256':sources[project]['source_sha256'],'all_current_files_match_frozen_source':True})
result={'auditor':'/root/release_audit','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope':'Working-tree precheck, exact hashes supplied by root; final Git-equivalence and main delivery remain pending',
        'final_git_freeze':None,'production_baseline_commit':PRODUCTION,'production_checks':source_checks,
        'expected_report_sha256':expected,'projects':[]}
for project in [P13,P16]:
    report=read(project+'/docs/reviews/creative-v3.json')
    metadata=read(project+'/project.json')
    record=metadata['current_review']['reports'][0]
    assert report['reviewer']=='/root/review_creative' and report['implementation_participation'] is False
    assert report['verdict']=='pass' and record['verdict']=='pass'
    assert record['report_sha256']==expected[project+'/docs/reviews/creative-v3.json']
    assert record['canonical_source_sha256']==report['reviewed_source_sha256']==sources[project]['source_sha256']
    assert metadata['delivery']['delivered'] is False
    assert record['reviewed_commit']==report['reviewed_commit']
    inventory=[]
    for rel,info in report['evidence_files'].items():
        path=project+'/docs/reviews/'+rel
        raw=(ROOT/path).read_bytes()
        assert len(raw)==info['bytes'] and sha(raw)==info['sha256'],path
        inventory.append({'path':path,**info})
    result['projects'].append({'project':project,'metadata_sha256':sha((ROOT/project/'project.json').read_bytes()),
        'reviewer':report['reviewer'],'verdict':report['verdict'],'findings':report['findings'],
        'evidence_file_count':len(inventory),'evidence_bytes':sum(x['bytes'] for x in inventory),'evidence_manifest':inventory})

old13=json.loads(gitblob(BASE,P13+'/docs/reviews/creative-v1.json'))
new13=read(P13+'/docs/reviews/creative-v3.json')
assert old13['reviewer']==new13['reviewer']
oldfind={x.get('id',x.get('finding_id')) for x in old13['findings']}
for f in new13['findings']:
    assert f['id'] in oldfind and f['status']=='closed'
result['P13_original_minor_identity']={'original_report_sha256':sha(gitblob(BASE,P13+'/docs/reviews/creative-v1.json')),
    'reviewer':old13['reviewer'],'finding':'P13-CR-OBS-001','final_status':'closed'}

old16=json.loads(gitblob(BASE,P16+'/docs/reviews/creative-v3.json'))
changed_prior_evidence=[]
for rel,info in old16['evidence_files'].items():
    raw=(ROOT/P16/'docs/reviews'/rel).read_bytes()
    if sha(raw)!=info['sha256']:
        changed_prior_evidence.append({'path':rel,'prior_sha256':info['sha256'],'current_sha256':sha(raw)})
assert [x['path'] for x in changed_prior_evidence]==['creative-v3-evidence/finalize_p16_review.py']
result['P16_prior_evidence_changes']=changed_prior_evidence
erratum=read(P16+'/docs/reviews/creative-v3-evidence/scalar-grid-erratum.json')
original_evidence=(ROOT/P16/erratum['independent_original_evidence']).read_bytes()
assert sha(original_evidence)==erratum['independent_original_evidence_sha256']

def header(archive,name):
    with archive.open(name) as f:
        assert f.read(6)==b'\x93NUMPY'
        major,minor=f.read(2)
        if major==1:n=struct.unpack('<H',f.read(2))[0]
        elif major in [2,3]:n=struct.unpack('<I',f.read(4))[0]
        else:raise AssertionError((major,minor))
        h=ast.literal_eval(f.read(n).decode('utf-8' if major==3 else 'latin1'))
        return {'shape':list(h['shape']),'dtype':h['descr'],'fortran_order':h['fortran_order']}
shapes=[]
for frame in [288,576,864,1152,1440,1728]:
    prefix=P16+'/outputs/v3/checkpoints/'
    partinfo=json.loads(gitblob(PRODUCTION,prefix+f'pair-{frame:04d}.npz.parts.json'))
    pieces=[]
    for part in partinfo['parts']:
        raw=gitblob(PRODUCTION,prefix+part['file'])
        assert len(raw)==part['bytes'] and sha(raw)==part['sha256']
        pieces.append(raw)
    raw=b''.join(pieces)
    assert len(raw)==partinfo['bytes'] and sha(raw)==partinfo['sha256']
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        p=header(archive,'p.npy');control=header(archive,'control_dye.npy');conservative=header(archive,'conservative_dye.npy')
    assert p['shape']==[180,320] and control['shape']==conservative['shape']==[2,540,960]
    shapes.append({'frame':frame,'pressure':p,'control_dye':control,'conservative_dye':conservative,
                   'raw_npz_sha256':partinfo['sha256']})
for actual,claimed in zip(shapes,erratum['all_six_original_state_records']):
    assert actual['frame']==claimed['frame']
    assert actual['pressure']['shape']==claimed['flow_pressure_shape']
    assert actual['control_dye']['shape']==claimed['control_dye_shape']
    assert actual['conservative_dye']['shape']==claimed['conservative_dye_shape']
result['P16_independent_git_NPY_header_check']={'method':'standard-library ZIP stream and NPY literal headers from exact reassembled tracked Git parts; no ignored NPZ cache and no product loader',
    'all_six_records_agree_with_erratum':True,'records':shapes,'erratum_sha256':sha((ROOT/P16/'docs/reviews/creative-v3-evidence/scalar-grid-erratum.json').read_bytes())}

selected=read('_lab/batches/20261202-d5305138/selected.json')
count=passed=0;unchanged=[];timestamp_changes=[]
for r in selected:
    path=r['path']+'/project.json';meta=read(path);cr=meta['current_review']
    needed=3 if r['research'] else 1
    assert cr['status']=='pass' and cr['completed_independent_reviewers']==cr['required_independent_reviewers']==needed
    assert len({x['reviewer'] for x in cr['reports']})==needed
    assert meta['delivery']['delivered'] is False
    for x in cr['reports']:
        assert sha((ROOT/r['path']/x['report']).read_bytes())==x['report_sha256']
    count+=len(cr['reports']);passed+=1
    if r['path'] not in [P13,P16]:
        prior=json.loads(gitblob(BASE,path));current=dict(meta)
        old_time=prior.pop('metadata_updated_utc',None)
        new_time=current.pop('metadata_updated_utc',None)
        assert current==prior,path
        if old_time!=new_time:
            timestamp_changes.append({'slot':r['slot'],'previous':old_time,'current':new_time})
        unchanged.append(r['slot'])
notes=(ROOT/'_lab/batches/20261202-d5305138/release-notes.md').read_bytes()
assert '16/16'.encode() in notes and '24/24'.encode() in notes
result['release_notes_sha256']=sha(notes)
result['other_metadata_semantics_equal_to_95c8a6']=unchanged
result['other_metadata_timestamp_only_changes']=timestamp_changes
state=read('_lab/batches/20261202-d5305138/state.json')
result['observed_working_batch_state']={k:state.get(k) for k in ['completed_projects','final_reviews_passed','final_review_reports']}
result['summary']={'metadata_pass_projects':passed,'matching_final_report_files':count,
    'checked_changed_projects':['P13','P16'],'production_files_checked':424,
    'all_reported_evidence_hashes_match':True,'P13_original_minor':'closed',
    'P16_erratum':'confirmed by six independent original Git NPZ headers',
    'declared_delivered':0,'immutable_final_git_equivalence':'pending','main_delivery':'pending'}
check_reports()
(OUT/'precheck.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
for p in result['projects']:print(p['project'],p['evidence_file_count'],p['evidence_bytes'])
print('Observed coordinator state:',result['observed_working_batch_state'])
