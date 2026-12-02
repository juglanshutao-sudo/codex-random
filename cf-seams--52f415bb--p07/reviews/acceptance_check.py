"""Fresh real NetCDF files; run with project dependencies, from project root."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import subprocess
import sys
from netCDF4 import Dataset

def create(p,clock,units, bounds=None, calendar='360_day'):
    with Dataset(str(p),'w') as ds:
        ds.createDimension('row',len(clock));v=ds.createVariable('time','f8',('row',))
        v.units=units;v.calendar=calendar;v[:]=clock
        if bounds is not None:
            ds.createDimension('vertices',2);e=ds.createVariable('edges','f8',('row','vertices'))
            e[:]=bounds;v.bounds='edges'
        ds.createVariable('payload','i4',('row',))[:]=list(range(len(clock)))
def inspect(out,files,*extra):
    cmd=[sys.executable,'-B','cf_seams.py','--json',str(out),*map(str,files),*extra]
    p=subprocess.run(cmd,capture_output=True,text=True)
    return p.returncode,json.loads(out.read_text())
def main():
    with TemporaryDirectory() as tmp:
        d=Path(tmp);out=d/'report.json'; a=d/'A.nc';b=d/'B.nc'; c=d/'C.nc'
        create(a,[18,6],'hours since 2012-02-30',[[24,12],[12,0]])
        create(b,[.5625],'days since 2012-02-30',[[.5,.625]])
        create(c,[3],'hours since 2012-03-01 02:00 +02:00',[[0,6]])
        sigs=[sha256(p.read_bytes()).digest() for p in [a,b,c]]
        rc,j=inspect(out,[b,c,a]);rc2,j2=inspect(out,[c,a,b])
        assert rc==rc2==1 and j==j2 and j['safe_order'] is None
        spans=j['groups'][0]['coverage'];ov=[s for s in spans if s['kind']=='overlap']
        assert len(ov)==1 and sorted(ov[0]['sources'])==[[str(a),0],[str(b),0]]
        assert ov[0]['start']=='2012-02-30T12:00:00' and ov[0]['end']=='2012-02-30T15:00:00'
        rc,j=inspect(out,[c,a]);assert rc==0 and j['safe_order']==[[str(a),1],[str(a),0],[str(c),0]]
        assert [sha256(p.read_bytes()).digest() for p in [a,b,c]]==sigs
        print('360_day reversed/offset/nested, 3 h overlap; valid order A1,A0,C0; input bytes unchanged')
        for name,base,offset in [('A','2000-01-01 00:00:00',1.5),('B','2000-01-01 00:00:00.000001',.5)]:
            create(d/(name+'.nc'),[offset],'microseconds since '+base,calendar='standard')
        rc,j=inspect(out,[a,b])
        print('same instant 1.5us/0.5us:',rc,'labels=',[s['time'] for s in j['groups'][0]['rows']],'duplicates=',len(j['groups'][0]['duplicates']))
        for name,base,bounds in [('A','2000-01-01 00:00:00',[1.5,4.5]),('B','2000-01-01 00:00:00.000001',[.5,3.5])]:
            create(d/(name+'.nc'),[3. if name=='A' else 2.],'microseconds since '+base,[bounds],calendar='standard')
        rc,j=inspect(out,[a,b]);print('same bounds span:',[(s['kind'],s['start'],s['end']) for s in j['groups'][0]['coverage']])
if __name__=='__main__':main()
