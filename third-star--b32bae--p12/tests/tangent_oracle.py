"""Independent 80-decimal-digit two-meridian calculation for the review case."""
import itertools
import json
from pathlib import Path
import subprocess
import mpmath as mp

mp.mp.dps = 80
rad = mp.pi/180
root = Path(__file__).resolve().parents[1]
policy = """
const S=require('./geometry.js');
const cases=JSON.parse(require('fs').readFileSync(0,'utf8'));
console.log(JSON.stringify(cases.map(([a,b])=>{const s=S.solve(a,b);return {kind:s.kind,points:s.points,margin:s.margin};})));
"""
fixtures=[]
for b_h,reverse in itertools.product(
        ('0.1599999999','0.15999999999999998','0.16','0.16000000000000003','0.1600000001'),
        (False,True)):
    pair=[dict(lat=.01,lon=23,h=.15),dict(lat=.02,lon=23,h=float(b_h))]
    fixtures.append((b_h,reverse,pair[::-1] if reverse else pair))
observed=json.loads(subprocess.check_output(['node','-e',policy],cwd=root,text=True,input=json.dumps([f[2] for f in fixtures])))
records=[]
for (b_h,reverse,_),result in zip(fixtures,observed):
    # Horizontal meridian axis U, polar axis Z, east-transverse axis T.
    # Both dot products involve only U,Z; two independent linear equations.
    p,q = mp.mpf('.01')*rad, mp.mpf('.02')*rad
    ga,gb=mp.sin(mp.mpf('.15')*rad),mp.sin(mp.mpf(b_h)*rad)
    U,Z=mp.lu_solve([[mp.cos(p),mp.sin(p)],[mp.cos(q),mp.sin(q)]],[ga,gb])
    margin=1-U*U-Z*Z
    if abs(margin)<mp.mpf('1e-70'): count=1
    else: count=2 if margin>0 else 0
    assert result['kind']==['none','one','two'][count]
    east=[mp.mpf(0)] if count==1 else ([mp.sqrt(margin),-mp.sqrt(margin)] if count==2 else [])
    oracle=[]
    for t in east:
        lon=23*rad
        oracle.append([U*mp.cos(lon)-t*mp.sin(lon),U*mp.sin(lon)+t*mp.cos(lon),Z])
    err=max((min(mp.norm(mp.matrix(actual)-mp.matrix(ref)) for actual in result['points']) for ref in oracle),default=0)
    assert err<mp.mpf('2e-14')
    records.append(dict(b_height=b_h,swapped=reverse,count=count,high_precision_margin=mp.nstr(margin,25),implementation_margin=result['margin'],max_unit_chord_error=float(err)))
print(json.dumps(dict(precision_decimal_digits=mp.mp.dps,method='meridian U,Z linear solve then transverse T from unit sphere',rows=records),indent=2))
