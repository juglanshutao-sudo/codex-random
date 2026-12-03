import argparse, hashlib, json, pathlib, subprocess, sys
from urllib.parse import unquote
from collections import Counter
parser=argparse.ArgumentParser(description='Check individual project records against this batch and the unified catalogue.')
parser.add_argument('--catalog',action='store_true',help='also verify all batch entries in the merged catalogue')
args=parser.parse_args()
here=pathlib.Path(__file__).resolve().parent
root=here.parents[2]
batch=here.name
slots=sorted(root.glob('*--0c9c--p*/project.json'), key=lambda f:f.parent.name[-2:])
def check(flag, message):
    if not flag: raise SystemExit(message)
check(len(slots)==16,f'{len(slots)} project records present')
if args.catalog:
    catalog={i['project_id']:i for i in json.loads((root/'_lab/catalog/projects.json').read_text()) if i.get('batch_id')==batch}
    check(len(catalog)==16,'missing batch catalogue entries')
counts=Counter()
owners=set()
for index,meta in enumerate(slots,1):
    path=meta.parent
    d=json.loads(meta.read_text())
    pid=f'{batch}-P{index:02}'
    check(d['project_id']==pid and d['batch_id']==batch, f'{path}: id mismatch')
    check(d['project_path']==path.name, f'{pid}: directory mismatch')
    owners.add(d['owner'])
    check(d['owner']==f'/root/p{index:02}',f'{pid}: owner mismatch')
    for key in ('demo','review'):
        entry=(path / d[key]).resolve()
        check(entry.is_relative_to(path) and entry.exists(), f'{pid}: missing {key}')
    check((path/'README.md').is_file() and bool(d['run']),f'{pid}: missing usage')
    review_files=list((path/'reviews').glob('*.md'))
    people=d['independent_reviewers']
    check(len(set(people))>= (3 if d['exploratory'] else 1) and d['owner'] not in people,f'{pid}: reviewer count or independence')
    for item in d['review_evidence']:
        check((path/item).is_file(),f'{pid}: missing review evidence {item}')
    check(len(review_files)>0,f'{pid}: no written assessment')
    counts['research']+=bool(d['exploratory']);counts['need']+=bool(d['demand_driven'])
    if args.catalog:
        row=catalog[pid];check(row['path']==path.name and row['source_sha256']==hashlib.sha256(meta.read_bytes()).hexdigest(),f'{pid}: stale catalogue entry')
    print(f'{pid}  {d["category"]}  {len(people)} independent reviewer(s)  {d["demo"]}')
check(len(owners)==16 and min(counts['research'],counts['need'])>=4,f'ownership/quota: {counts}')
print(f'{len(slots)} project records; {counts["research"]} research and {counts["need"]} demand-driven.')
