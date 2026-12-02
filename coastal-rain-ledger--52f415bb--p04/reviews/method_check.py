"""Exhaustive joint wet-support oracle on small spherical masks. Run from project."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path.cwd()))
from ledger import region_bounds

def cli(case, region=None):
    with TemporaryDirectory() as td:
        p=Path(td); inp=p/'case.json';inp.write_text(json.dumps(case));extra=[]
        if region is not None:
            q=p/'region.json';q.write_text(json.dumps(region));extra=['--region',str(q)]
        proc=subprocess.run([sys.executable,'-B','ledger.py',str(inp),'--out',str(p/'out'),*extra],
                            capture_output=True,text=True)
        return proc.returncode, json.loads((p/'out'/'budget.json').read_text()) if proc.returncode==0 else proc.stderr

def main():
    globe={'source':{'lon':[-11,40.619,331.872,349],'lat':[-90,90],'wet_fraction':[[1,1,1]],'depth_mm':[[1,1,1]]},
           'target':{'lon':[0,360],'lat':[-90,90]}}
    rc,ans=cli(globe); assert rc==0 and math.isclose(ans['target_total_m3'],4*math.pi*6371000**2/1000,rel_tol=1e-13)
    print('full globe volume',ans['target_total_m3'],'closure',ans['relative_closure'])
    globe['source']['lon'][-1]=349.000001
    rc,msg=cli(globe);print('excess',rc,msg.strip());assert rc==2
    src={'lon':[176,-180,-176],'lat':[-30,30],'wet_fraction':[[.25,.5]],'depth_mm':[[7,11]]}
    case={'source':src,'target':{'lon':[176,177,178,179,-180,-179,-178,-177,-176],'lat':[-30,30]}}
    wet=[(frozenset(a),frozenset(b)) for a in itertools.combinations(range(4),1)
         for b in itertools.combinations(range(4,8),2)]
    area=6371000**2*math.pi/180*(2*math.sin(math.pi/6))/1000
    maxerr=0
    for n in range(1,256):
        select=[k for k in range(8) if n&(1<<k)]
        region=[[0,k] for k in select]
        vals=[sum(7*(k in a)+11*(k in b) for k in select) for a,b in wet]
        e=(min(vals),sum(vals)/len(vals),max(vals));ans=region_bounds(case,region)
        errors=[abs(ans[key]/area-v) for key,v in zip(('lower_m3','uniform_m3','upper_m3'),e)]
        maxerr=max(maxerr,*errors)
        assert max(errors)<1e-11
        if n==0b11101101:
            rc,opened=cli(case,region);assert rc==0 and opened['region']==ans
            print('disconnected selection',select,'independent min,mean,max [one-degree×mm]',e)
    print('regions=255 configurations per region=24 max normalized discrepancy=',maxerr)
    for bad in [[[0,0],[0,0]],[[1,0]]]:
        rc,msg=cli(case,bad); assert rc==2
    print('duplicate and out-of-grid selections rejected (exit 2)')
if __name__=='__main__':main()
