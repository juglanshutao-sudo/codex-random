import json,subprocess,sys,tempfile
from decimal import Decimal as D, getcontext
from pathlib import Path
getcontext().prec=70
project=Path(sys.argv[1]); sys.path.insert(0,str(project))
from sections import SectionModel

with tempfile.TemporaryDirectory() as folder:
    cfg=Path(folder)/'config.json'
    for radii,edges,ps in [(['1','1.0000000000001','3'],['0','.4','.8','3'],['.2','.4','.4']),
                           (['1','1.0000000000001','3'],['0','.5','.8','3'],['.35','.25','.4']),
                           (['1','1.00000000000008','2.8'],['0','.35','.78','2.8'],['.25','.25','.5'])]:
        rr=list(map(D,radii)); cuts=list(map(D,edges)); p=list(map(D,ps)); cols=[]; obs=[]
        def z(r,x):return max(D(0),r*r-x*x).sqrt()
        for x in cuts[1:-1]:
            cols.append([1-z(r,x)/r for r in rr]); obs.append(1-sum(v*z(r,x) for r,v in zip(rr,p))/sum(v*r for r,v in zip(rr,p)))
        a,b=cols; minor=(a[0]-a[2])*(b[1]-b[2])-(a[1]-a[2])*(b[0]-b[2]);assert minor!=0
        y=[float(obs[0]),float(obs[1]-obs[0]),float(1-obs[1])]; nr=list(map(float,radii)); ne=list(map(float,edges))
        cfg.write_text(json.dumps(dict(radii=nr,edges=ne,probabilities=y,target_radius=1)))
        cli=subprocess.run([sys.executable,'-B',str(project/'plan.py'),str(cfg)],capture_output=True,text=True)
        print('radii/cuts/minor',radii,edges,minor,'CLI',cli.returncode,cli.stderr.strip());assert cli.returncode==2 and 'unresolved' in cli.stderr
        model=SectionModel(nr,ne)
        try:model.equivalent_populations(y,list(map(float,ps)))
        except RuntimeError as error:assert 'unresolved' in str(error)
        else:raise AssertionError('reference path fabricated a range')
