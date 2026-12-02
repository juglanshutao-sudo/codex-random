"""Run against the normal CLI. Physical side lengths come from LOC AFC Don Yoder catalogue, RYJ 4339."""
import csv,io,json,subprocess,sys,tempfile
from pathlib import Path
app=Path(sys.argv[1]).resolve()/'side_index.py'
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp); ref='LOC AFC Don Yoder RYJ 4339, finding aid p35'
 (d/'manifest').write_text(json.dumps(dict(access_id='review-concatenation',clock='retained-side-elapsed',assembly='ordered-concatenation',sides=[dict(id='A',duration='30:23',source=ref),dict(id='B',duration='17:40',source=ref)])))
 def run(*args):return subprocess.run([sys.executable,str(app),*args],cwd=d,capture_output=True,text=True)
 def case(rows,out):
  with (d/'entries').open('w',newline='') as f:
   w=csv.writer(f);w.writerow(('id','local','side','title','synopsis','source')); w.writerows(rows)
  r=run('check','manifest','entries','--out',out)
  return r,json.loads((d/out/'review.json').read_text())
 rows=[('q1','28:00','','chapter 1','','probe card'),('q2','00:01','','chapter 2','line one\rline two','probe card')]
 r,j=case(rows,'one'); print('two unique inferred sides',r.returncode,[(e['id'],e['candidates']) for e in j['entries']]);assert j['resolved']==2 and j['entries'][1]['candidates']==[{'side':'B','access':'00:30:24'}]
 with (d/'one/resolved.csv').open(newline='') as f: exported=list(csv.DictReader(f))
 print('CR field roundtrip',len(exported),repr(exported[1]['synopsis']), 'expected two rows with embedded CR')
 rows=[('k','01:00','','ambiguous cue','','probe card')];r,j=case(rows,'two')
 for side in ['A','B']:
  out=run('witness','manifest','entries','k',side); fields=next(csv.DictReader(io.StringIO(out.stdout)));print('witness',side,fields['access'], 'columns',','.join(fields))
 r,j=case([('k','30:23','','endpoint','','probe card')],'three');print('first-row contradiction',r.returncode, r.stdout.strip().splitlines()[:2])
