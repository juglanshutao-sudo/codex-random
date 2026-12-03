"""Reconstruct the set of NOAA fixed cells with valid positive uncertainty from exported row runs."""
import csv,json,subprocess,sys
from pathlib import Path
import h5py,numpy as np
out=Path(sys.argv[1]);out.mkdir(parents=True)
src=Path('samples/D00158_MB_4m_MLLW_1of11.bag')
with h5py.File(src) as f:
    z,u=(f['BAG_root/'+k] for k in ['elevation','uncertainty'])
    expected=(z[:]!=z.fillvalue)&(u[:]!=u.fillvalue)&(u[:]>0)&np.isfinite(z[:])&np.isfinite(u[:])
def scan(label,source,args):
    dst=out/label
    p=subprocess.run([sys.executable,'shoal.py',source,*args,'--out',dst],capture_output=True,text=True)
    print(label,'exit',p.returncode,p.stderr.strip())
    return dst,p
where,p=scan('compact',src,['--threshold','0','--detail','runs','--block','37']);assert p.returncode==0
actual=np.zeros_like(expected)
with (where/'runs.csv').open() as f:runs=list(csv.DictReader(f))
for r in runs:
    a,b,y=[int(r[k]) for k in ['col_start','col_stop','row']]
    assert not actual[y,a:b].any()
    actual[y,a:b]=True
assert np.array_equal(expected,actual)
print('HDF full bitmap vs runs',expected.shape,len(runs),int(expected.sum()),'mismatching cells',int(np.count_nonzero(expected!=actual)))
with (where/'regions.csv').open() as f:regs=list(csv.DictReader(f))
print('regions',len(regs),'sum nodes',sum(int(r['nodes']) for r in regs))
u='samples/D00158_MB_VR_MLLW_7of11.bag'
for i,(t,v) in enumerate([('25.67462158203124999999',1),('25.67462158203125',0),('25.6746215820312500001',0)]):
    q,p=scan('eps'+str(i),u,['--threshold',t,'--layer','fine-2-3','--bbox','598550','2798440','598565','2798460','--detail','regions'])
    with (q/'layers.csv').open() as f:hit=int(next(csv.DictReader(f))['over_threshold'])
    print('strict cutoff',t,hit);assert hit==v
q,p=scan('compact',src,['--threshold','0']);assert p.returncode==2
