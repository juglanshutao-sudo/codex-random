"""Independent station-relative cell oracle through the normal CLI."""
from collections import defaultdict
from datetime import datetime, timedelta
import csv,json,shutil,subprocess,sys,tempfile
from pathlib import Path
root=Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp);f=tmp/'in';shutil.copytree(root/'examples/camtrapr-staggered',f)
    cfg=json.loads((f/'settings.json').read_text())
    def cli(*args):
        res=subprocess.run([sys.executable,'-B','station.py',*map(str,args)],cwd=root,capture_output=True,text=True)
        return res.returncode,res.stdout,res.stderr
    def compare(label,config):
        st=tmp/(label+'.json');st.write_text(json.dumps(config))
        out=tmp/label;rc,s,e=cli('build',f,out,'--settings',st);assert rc==0,e
        cells=list(map(json.loads,(out/'cells.jsonl').read_text().splitlines()))
        deps={r['deploymentID']:r for r in csv.DictReader((f/'deployments.csv').open())}
        obs=list(csv.DictReader((f/'observations.csv').open()))
        def at(s):return datetime.fromisoformat(s)
        results={}
        for c in cells:
            site=c['locationID'];n=c['occasion'];d=next(x for x in deps.values() if x['locationID']==site)
            start=at(config['station_starts'][site])+timedelta(days=7*(n-1));end=start+timedelta(days=7)
            days=max(timedelta(0),min(end,at(d['deploymentEnd']))-max(start,at(d['deploymentStart']))).total_seconds()/86400
            yes=any(start<=at(o['eventStart'])<end and o['deploymentID']==d['deploymentID'] for o in obs)
            val='1' if yes else '0' if days else 'NA'
            assert (at(c['start_utc']),c['detection'],c['station_microseconds'])==(start,val,round(days*86400e6)),(label,c)
            assert abs(c['station_days']-days)<0.5e-10+1e-15
            results[site,n]=val,days
        print(label,'21/21 independent cell comparisons passed')
        for k in ['StationA','StationB','StationC']:
            print(k,'history',','.join(results[k,i][0] for i in range(1,8)),'days',','.join(str(results[k,i][1]) for i in range(1,8)))
        return results
    original=compare('standard',cfg)
    with (f/'observations.csv').open('a') as fp:
        fp.write('border,B,2009-04-10T00:00:00+08:00,2009-04-10T00:00:00+08:00,animal,event,VTA\n')
    later={**cfg,'station_starts':{**cfg['station_starts'],'StationB':'2009-04-03T00:01:00+08:00'}}
    # The new boundary record lands in O1, one minute before B's shifted O2.
    own=compare('one-minute',later)
    assert original['StationB',1][0]=='0' and own['StationB',1][0]=='1'
    for label,instant,expected in [('invalid','2009-04-02T00:00:00+07:60',2),('quarter','2009-04-01T21:45:00+05:45',0)]:
        changed={**cfg,'station_starts':{**cfg['station_starts'],'StationA':instant}}
        st=tmp/(label+'.json');st.write_text(json.dumps(changed));rc,out,err=cli('build',f,tmp/label,'--settings',st)
        print(label,'return',rc,'output exists',(tmp/label).exists(),err.strip())
        assert rc==expected
        if rc:
            assert not (tmp/label).exists()
        else:
            rc,out,err=cli('explain',tmp/label,'StationA',1)
            assert json.loads(out)['start_utc']=='2009-04-01T16:00:00Z'
