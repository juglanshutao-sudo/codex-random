"""Exercise CLI peak/valley breakpoints and synthetic generator limits."""
from pathlib import Path
import csv,subprocess,sys,tempfile,json
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'sample.csv'
    for valley,expected in [(.7999999,True),(.8,True),(.8000001,False)]:
        profile=[0,1,valley,1,0,0]
        with f.open('w') as t:
            w=csv.writer(t);w.writerow(('radius','density'))
            for i,v in enumerate(profile): w.writerow(((i+.5)/len(profile),v))
        run=subprocess.check_output([sys.executable,'rim.py','diagnose',str(f),'1','3'])
        res=json.loads(run);assert res['resolved']==expected and res['valley_index']==2
        print(valley,res['resolved'],res['reason'],res['pair'],res['valley_drop_fraction'])
    f.unlink()
    for width in ('0.00099','0.001','32','32.00001'):
        target=Path(d)/('width-'+width+'.csv')
        r=subprocess.run([sys.executable,'rim.py','synth',str(target),'--width',width],capture_output=True,text=True)
        print(width,r.returncode,target.exists(),r.stdout.strip() or r.stderr.strip())
        assert target.exists()==(float(width) in (.001,32))
