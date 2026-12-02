"""Independent integer-time enumerator on equatorial quarter-degree-grid nights.
Checks every possible integer exposure start and every forced alternative.
"""
import json, random, subprocess,sys,tempfile
from pathlib import Path
p=Path(sys.argv[1]).resolve()
def cli(*args):
    cp=subprocess.run([sys.executable,str(p/'night_queue.py'),*map(str,args)],capture_output=True,text=True)
    assert cp.returncode==0,(args,cp.stderr)
    return cp.stdout
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    cli('plan',p/'examples/wrap-night.json','-o',d/'ref.json')
    ref=json.loads((d/'ref.json').read_text())
    print('P15 example',ref['route'],ref['priority'],ref['finish_s'],ref['slew_arcsec'],cli('check',p/'examples/wrap-night.json',d/'ref.json','--oracle').strip())
    checked=states=forc=inf=0
    for seed in range(33,63):
        rng=random.Random(seed)
        paths=[rng.choice([0,1,-2,2]) for _ in range(4)]
        targets=[]
        for i,pos in enumerate(paths):
            windows=[]
            for j in range(rng.randrange(1,4)):
                a,b=sorted([rng.randrange(15),rng.randrange(15)])
                windows.append([a,b])
            targets.append(dict(id=chr(90-i),pointing=dict(ra_deg=(pos*.25)%360,dec_deg=0),windows=windows,priority=rng.randint(1,4),exposure_s=rng.randint(1,3)))
        budget=rng.randint(1,7)
        data=dict(night_s=14,start=dict(ra_deg=0,dec_deg=0),targets=targets,slew_rate_arcsec_s=900,slew_budget_arcsec=budget*900)
        (d/'m.json').write_text(json.dumps(data))
        cli('plan',d/'m.json','-o',d/'plan.json')
        actual=json.loads((d/'plan.json').read_text())
        results=[]
        def walk(route,pos,end,spent,gain):
            results.append((-gain,end,spent*900,route))
            for i,t in enumerate(targets):
                if t['id'] in route: continue
                leg=abs(paths[i]-pos)
                if spent+leg>budget: continue
                for s in range(end+leg,15):
                    f=s+t['exposure_s']
                    if any(lo<=s and f<=hi for lo,hi in t['windows']):
                        walk(route+(t['id'],),paths[i],f,spent+leg,gain+t['priority'])
        walk((),0,0,0,0)
        best=min(results)
        assert best==(-actual['priority'],actual['finish_s'],actual['slew_arcsec'],tuple(actual['route'])),(seed,best,actual)
        for row in actual['omissions']:
            subset=[s for s in results if row['target'] in s[3]]
            if subset:
                assert min(subset)==(-row['best_with_priority'],row['best_with_finish_s'],row['best_with_slew_arcsec'],tuple(row['best_with_route']))
                forc+=1
            else:
                assert row['reason']=='no feasible route contains target'
                inf+=1
        states+=len(results); checked+=1
    print('P15 independent all-start-times nights',checked,'feasible timed prefixes',states,'feasible forced alternatives',forc,'infeasible omissions',inf)
