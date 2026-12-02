import csv,json,sys,tempfile,subprocess,shlex
from pathlib import Path
def run(name,*args,rc=0):
    cmd=[sys.executable,'-B',name,*map(str,args)]
    p=subprocess.run(cmd,text=True,capture_output=True)
    print('$',shlex.join(cmd),'exit',p.returncode,p.stdout.strip(),p.stderr.strip())
    assert p.returncode==rc

def create(path,ids,amounts):
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['id','date','amount','account','currency'])
        w.writerows([k,'2026-11-30',amt,"'-co-op",'JPY'] for k,amt in zip(ids,amounts))
with tempfile.TemporaryDirectory() as d:
    t=Path(d); bank=t/'bank.csv'; post=t/'post.csv'; orig=t/'report'; conf=t/'confirmed'; replay=t/'replay'
    banks=['-101',"'-101","''-101"]; posts=['-01',"'-01","''-01"]
    create(bank,banks,[25]*3);create(post,posts,[25]*3)
    run('batch_balance.py',bank,post,'--out',orig,'--scale','JPY=0','--window',0,'--max-group',1)
    with (orig/'witnesses.csv').open() as f: rows=list(csv.DictReader(f))
    seen=lambda col:sorted({r[col] for r in rows})
    print('encoded sheet bank IDs / posting IDs',seen('bank_id'),seen('posting_id'))
    assert len(seen('bank_id'))==len(seen('posting_id'))==3
    run('export_locks.py',orig/'review.json',bank,post,'--component',1,'--witness','alternative-2','--out',conf)
    receipt=json.loads((conf/'receipt.json').read_text())
    print('selected allocation',receipt['allocation'],'locks', (conf/'locks.csv').read_text(),'receipt digests',receipt['normalized_source_sha256'])
    run('batch_balance.py',bank,post,'--locks',conf/'locks.csv','--out',replay,*receipt['replay_flags'])
    checked=json.loads((replay/'review.json').read_text())
    assert checked['locks']==receipt['allocation'] and set(checked['locks'])==set(banks)
    assert all(r['status']=='locked' and r['chosen_postings']==receipt['allocation'][r['id']] for r in checked['statements'])
    create(post,posts,[25,25,26])
    run('export_locks.py',orig/'review.json',bank,post,'--component',1,'--witness','alternative-2','--out',t/'bad-source',rc=2)
    assert not (t/'bad-source').exists()
    create(post,posts,[25,25,25])
    forged=json.loads((orig/'review.json').read_text());forged['components'][0]['alternatives'][0]['allocation'][banks[0]]=[]
    (t/'forged.json').write_text(json.dumps(forged))
    run('export_locks.py',t/'forged.json',bank,post,'--component',1,'--witness','alternative-1','--out',t/'bad-review',rc=2)
    assert not (t/'bad-review').exists()
