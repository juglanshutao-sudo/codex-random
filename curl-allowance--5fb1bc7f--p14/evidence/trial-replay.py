"""Run fresh V3 from normal CLI entry points and reconcile three-colour paper balances."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def obj(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run():
    with tempfile.TemporaryDirectory(prefix='curl-v3-') as tmp:
        d=Path(tmp)
        def call(*args,code=0):
            proc=subprocess.run([sys.executable,str(root/'curl.py'),*map(str,args)],cwd=root,capture_output=True,text=True)
            print('$ curl.py',' '.join(str(a).replace(tmp,'<tmp>') for a in args),'exit',proc.returncode)
            if proc.returncode!=code:raise RuntimeError(proc.stderr+proc.stdout)
            print((proc.stdout+proc.stderr).replace(tmp,'<tmp>').strip())
            return proc
        bundle=d/'kit'
        call('new',d/'score.json');call('export',d/'score.json',bundle)
        call('reopen',bundle);call('trial-sheet',bundle,d/'blank.json')
        blank=obj(d/'blank.json');assert len(blank['observations'])==16
        assert all(i['trim_mm'] is None and i['release_mm'] is None for i in blank['observations'])
        log=obj(root/'examples/trial-session.json')
        for key in ('score_sha256','plan_sha256'):assert blank[key]==log[key]
        prior={f:sha(bundle/f) for f in ('score.json','plan.json','kit.pdf','cuts.csv','materials.csv')}
        call('trial-report',bundle,root/'examples/trial-session.json',d/'report.json')
        report=obj(d/'report.json')
        expected={'J1':('within',180),'J2':('below',113),'V1':('above',216),'V2':('target_missed',191),
                  'O2':('within',94),'O4':('above',79),'O3':('pending',None)}
        assert {r['part']:(r['result'],r.get('used_mm')) for r in report['observations']}==expected
        assert [r['extra_mm'] for r in report['observations'] if r.get('extra_mm',0)]==[10]
        assert {f:sha(bundle/f) for f in prior}==prior
        print('PASS per-trial independent hand ledger; original five production files byte-identical')
        plan=obj(bundle/'plan.json');score=obj(bundle/'score.json')
        for batch,group in plan['groups'].items():
            totals=dict(stock=0,cut=0,kerf=0,trim=0,reusable=0,scrap=0,unopened=0)
            for stock in group['stocks']:
                totals['stock']+=stock['length_mm']
                if stock['cuts']:totals['trim']+=2*score['trim_each_mm']
                for cut in stock['cuts']:
                    totals['cut']+=cut['end_mm']-cut['start_mm']
                    totals['kerf']+=cut['kerf_end_mm']-cut['end_mm']
                if stock['offcut_kind']!='none':totals[stock['offcut_kind']]+=stock['remaining']
            assert totals['stock']==sum(v for k,v in totals.items() if k!='stock')
            print('Stock conservation',batch,totals)
        def write_bad(name,change):
            invalid=copy.deepcopy(log);change(invalid);target=d/(name+'.json')
            target.write_text(json.dumps(invalid))
            call('trial-report',bundle,target,d/(name+'-out.json'),code=2)
            assert not (d/(name+'-out.json')).exists()
        write_bad('incomplete',lambda i:i['observations'][0].update(trim_mm=None))
        write_bad('foreign-score',lambda i:i.update(score_sha256='0'*64))
        write_bad('foreign-plan',lambda i:i.update(plan_sha256='0'*64))
        write_bad('no-operator',lambda i:i.update(operator=''))
        write_bad('duplicate',lambda i:i['observations'].append(i['observations'][0]))
        print('PASS incomplete records, foreign score, foreign plan, missing operator and duplicate identities refused')
if __name__=='__main__':run()
