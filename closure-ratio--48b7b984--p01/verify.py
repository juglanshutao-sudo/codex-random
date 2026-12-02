"""Black-box V1 checks, including the normal CLI and failing CLI paths."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run():
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        tab = Path(tmp)/'input.csv'
        def invoke(content, *args):
            tab.write_text(content,encoding='utf-8')
            return subprocess.run([sys.executable,str(ROOT/'closure.py'),str(tab),'--pair','food','transport',*args],
                                  capture_output=True,text=True)
        budget = (ROOT/'data/budget.csv').read_text()
        opts = ['--keep','food','transport','utilities','--keep','food','transport','rent',
                '--keep','food','transport','--scales','.25','2','10','.5','5','20']
        result = invoke(budget,*opts)
        saved = json.loads((ROOT/'demo/budget.json').read_text())
        assert result.returncode==0 and json.loads(result.stdout)==saved
        results.append({'check':'saved_demo_replayed','status':'pass'})
        with (ROOT/'evidence/v0/sweep.csv').open() as stream:
            baseline = list(csv.DictReader(stream))[-1]
        for view,key in zip(saved['views'],('full_r','without_D_r')):
            assert abs(view['pearson']['value']-float(baseline[key])) < 1e-13
        for view in saved['views']:
            assert view['pearson']==view['scaled_pearson']
            assert abs(view['vlr']-float(baseline['vlr_direct']))<1e-12
            assert all(abs(sum(map(float,r['percent'].values()))-100)<1e-12 for r in view['rows'])
        assert saved['views'][3]['pearson']['value']==-1
        results.append({'check':'all_four_views_row_scales_and_independent_rational_V0','status':'pass'})
        domains = [
            ('zero',budget.replace('unit1,2','unit1,0'),[]),
            ('negative',budget.replace('unit1,2','unit1,-2'),[]),
            ('nan',budget.replace('unit1,2','unit1,NaN'),[]),
            ('duplicate_id',budget.replace('unit2','unit1'),[]),
            ('duplicate_header',budget.replace('utilities','transport'),[]),
            ('missing_cell',budget.replace('5,3,2','5,3',1),[]),
            ('unknown_part',budget,['--keep','food','transport','missing']),
            ('target_removed',budget,['--keep','transport','rent']),
            ('scale_length',budget,['--scales','1','2']),
            ('zero_scale',budget,['--scales','0']),
            ('invalid_tol',budget,['--tol','NaN']),
            ('single_row','sample,food,transport\nu,1,2\n',[]),
        ]
        for case,content,args in domains:
            p = invoke(content,*args)
            assert p.returncode==2 and 'input error:' in p.stderr and not p.stdout, case
            results.append(dict(check=case,returncode=p.returncode,stderr=p.stderr.strip()))
        prop = 'sample,food,transport\na,1,2\nb,3,6\nc,5,10\n'
        p = json.loads(invoke(prop).stdout)
        assert p['views'][0]['pearson']['value'] is None and p['views'][0]['vlr']==0
        results.append(dict(check='proportional_pair_constant_shares',value=p['views'][0]['pearson']))
        near = 'sample,food,transport\na,1,1\nb,1.0000000000001,1\n'
        v = json.loads(invoke(near).stdout)['views'][0]
        assert v['pearson']['status'].startswith('near_constant')
        assert json.loads(invoke(near,'--tol','0').stdout)['views'][0]['pearson']['value']==-1
        results.append(dict(check='near_constant_tolerance',value=v['pearson']))
        # Independent published scikit-bio example. The log amounts form these columns.
        logs = [(1,2,2),(2,3,3),(2,6,12)]
        for a,b,want in [(0,1,3),(0,2,27),(1,2,12)]:
            text = 'sample,food,transport\n'+''.join(f'{i},{math.exp(row[a])},{math.exp(row[b])}\n'
                                                    for i,row in enumerate(logs))
            v = json.loads(invoke(text).stdout)['views'][0]['vlr']
            assert abs(v-want)<1e-12
            results.append(dict(check=f'scikit_bio_{a}_{b}',reference=want,observed=v))
    print(json.dumps(results,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    run()
