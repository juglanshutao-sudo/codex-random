#!/usr/bin/env python3
"""Audit later metadata/review freeze against already byte-audited production."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import urllib.parse

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE='cb1977c644db69e08d3b51a6bfe82b93224fc299'
EXCLUDE={'project.json','docs/owner-report.md','docs/iterations.md'}
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('commit')
parser.add_argument('--label',required=True)
args=parser.parse_args()
assert Path(args.label).name==args.label
OUT=HERE/args.label
OUT.mkdir(exist_ok=True)

def git(*argv):return subprocess.check_output(['git',*argv],cwd=ROOT)
commit=git('rev-parse',args.commit).decode().strip()
def blob(path):return git('show',commit+':'+path)
def read(path):return json.loads(blob(path))
selected=read('_lab/batches/20261202-d5305138/selected.json')
project_paths={r['path'] for r in selected}
def tree(c):
    result={}
    for line in git('ls-tree','-r','-z',c,'--',*project_paths).split(b'\0'):
        if line:
            head,path=line.split(b'\t');mode,kind,oid=head.decode().split()
            result[path.decode()]={'mode':mode,'kind':kind,'git_oid':oid}
    return result
oldtree=tree(BASE);newtree=tree(commit)
def production(path):
    root,rel=path.split('/',1)
    return root in project_paths and rel not in EXCLUDE and not rel.startswith('docs/reviews/')
oldprod={p:v for p,v in oldtree.items() if production(p)}
newprod={p:v for p,v in newtree.items() if production(p)}
production_changes=[{'path':p,'old':oldprod.get(p),'new':newprod.get(p)} for p in sorted(set(oldprod)|set(newprod)) if oldprod.get(p)!=newprod.get(p)]
assert not production_changes,production_changes
baseline=json.loads((HERE/'preflight-cb1977/source-manifests.json').read_text())
canonical={p['project']:p['source_sha256'] for p in baseline}
result={'auditor':'/root/release_audit','implementation_participation':False,
        'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'fixed_commit':commit,'byte_audited_baseline_commit':BASE,
        'production_file_count':len(newprod),'production_changes':production_changes,
        'production_equivalence_method':'exact path/mode/kind/Git blob identity against fully SHA-256-audited baseline',
        'projects':[],'important_findings':[]}
for r in selected:
    p=r['path'];meta=read(p+'/project.json');cr=meta['current_review']
    assert meta['owner']==r['owner'] and meta['slot']==r['slot'] and meta['path']==p
    required=3 if r['research'] else 1
    assert cr['required_independent_reviewers']==required
    reports=[]
    for listed in cr['reports']:
        raw=blob(p+'/'+listed['report']);actual=json.loads(raw)
        digest=hashlib.sha256(raw).hexdigest()
        assert listed['report_sha256']==digest,(r['slot'],'report sha')
        identity=actual['reviewer']
        if isinstance(identity,dict):
            assert identity.get('implementation_participation') is False
            identity=identity['identity']
        assert listed['reviewer']==identity
        for k in ['verdict','reviewed_commit']:
            assert listed[k]==actual[k],(r['slot'],k)
        assert listed['canonical_source_sha256']==actual['reviewed_source_sha256']==canonical[p]
        assert listed['reviewer']!=meta['owner']
        assert listed['reviewed_project_tree']==actual.get('reviewed_tree',actual.get('reviewed_project_tree'))
        assert actual['verdict']=='pass'
        fs=actual.get('findings',[])
        for f in fs:
            if f.get('severity','').lower() in ['critical','important']:
                assert f.get('status')=='closed',f
                result['important_findings'].append({'slot':r['slot'],'reviewer':identity,
                    'report':p+'/'+listed['report'],'id':f.get('id',f.get('finding_id')),
                    'severity':f['severity'],'status':f['status']})
        reports.append({'path':listed['report'],'report_sha256':digest,'reviewer':identity,
                        'reviewed_commit':actual['reviewed_commit'],'source_sha256':actual['reviewed_source_sha256'],
                        'verdict':actual['verdict']})
    assert set(meta['final_review_json'])=={x['path'] for x in reports}
    for path in meta['final_review_reports']:assert p+'/'+path in newtree
    passed=len({x['reviewer'] for x in reports})>=required
    assert cr['completed_independent_reviewers']==len({x['reviewer'] for x in reports})
    if passed:
        assert cr['status']==meta['review_status']=='pass'
        assert meta['status']=='reviewed_pending_integration'
        assert meta['source_binding']['canonical_sha256']==canonical[p]
    else:
        assert meta['status']=='implemented_pending_review'
        assert cr['status']==meta['review_status']=='pending_final_independent_review'
    assert meta['delivery']['delivered'] is False
    assert meta['delivery']['main_commit'] is None and meta['delivery']['remote_readback'] is None
    for license_file in meta['license_record']['files']:assert p+'/'+license_file in newtree
    result['projects'].append({'slot':r['slot'],'owner':meta['owner'],'metadata_status':meta['status'],
                               'review_status':cr['status'],'required_reviewers':required,'reports':reports,
                               'passed':passed,'delivery':meta['delivery'],'license_record':meta['license_record']})

p16='vorticity-triptych--d5305138--p16'
report=read(p16+'/docs/reviews/creative-v3.json')
inventory=[]
for rel,info in report['evidence_files'].items():
    path=p16+'/docs/reviews/'+rel
    raw=blob(path)
    assert len(raw)==info['bytes'] and hashlib.sha256(raw).hexdigest()==info['sha256'],path
    inventory.append({'path':path,**info})
result['P16_final_evidence_inventory']={'files':len(inventory),'bytes':sum(x['bytes'] for x in inventory),
    'all_fixed_git_blob_hashes_match':True,'files_manifest':inventory,
    'report_json_sha256':hashlib.sha256(blob(p16+'/docs/reviews/creative-v3.json')).hexdigest(),
    'report_markdown_sha256':hashlib.sha256(blob(p16+'/docs/reviews/creative-v3.md')).hexdigest()}

allpaths=set(git('ls-tree','-r','--name-only',commit).decode().splitlines())
def exists(p):return p in allpaths or any(x.startswith(p.rstrip('/')+'/') for x in allpaths)
gallery='_lab/batches/20261202-d5305138/gallery.md'
release='_lab/batches/20261202-d5305138/release-notes.md'
images=[];links=[]
for doc in [gallery,release]:
    content=blob(doc).decode()
    for image,label,target in re.findall(r'(!?)\[([^\]\n]*)\]\(([^)\n]+)\)',content):
        if target.startswith(('https:','http:','#')):continue
        pieces=[]
        for piece in (PurePosixPath(doc).parent/urllib.parse.unquote(target.split('#')[0])).parts:
            if piece=='..':pieces.pop()
            elif piece!='.':pieces.append(piece)
        path='/'.join(pieces)
        assert exists(path),(doc,target,path)
        links.append({'document':doc,'target':target,'path':path})
        if image:
            raw=blob(path);assert raw.startswith(b'\x89PNG\r\n\x1a\n')
            images.append({'document':doc,'path':path,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
result['gallery_and_release_links']={'links_checked':len(links),'missing':[],'images':images}
assert len(images)==14
policy=blob(release).decode()
assert 'P01–P06、P16' in policy and '不替用户新增开放源码许可' in policy and '第三方库、字体和引用作品仍保留各自条款' in policy
result['RA-M001']={'severity':'Minor','status':'closed','closed_by':'/root/release_audit',
    'resolution':'Actual saved batch license policy explicitly grants no additional reuse permission for P01-P06/P16; project metadata agrees; existing and third-party licenses retain their scopes.',
    'policy_file':release,'policy_sha256':hashlib.sha256(blob(release)).hexdigest(),'commit':commit}
state=read('_lab/batches/20261202-d5305138/state.json')
passed=sum(x['passed'] for x in result['projects']);count=sum(len(x['reports']) for x in result['projects'])
assert state['completed_projects']==0 and state['final_reviews_passed']==passed and state['final_review_reports']==count
result['summary']={'projects':len(selected),'matching_final_pass_projects':passed,'final_report_count':count,
    'required_final_report_count':sum(x['required_reviewers'] for x in result['projects']),
    'closed_important_findings':len(result['important_findings']),
    'pending_projects':[x['slot'] for x in result['projects'] if not x['passed']],
    'delivered':0,'source_files_unchanged':len(newprod),'gallery_images':len(images),
    'RA-M001':'closed','final_release_gate':'pending'}
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
print('P16 evidence files:',len(inventory),'bytes:',sum(x['bytes'] for x in inventory))
