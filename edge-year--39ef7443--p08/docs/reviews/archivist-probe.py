"""Independent known-row and input integrity checks against Kodak TI-2660 pages 1–2."""
import json,subprocess,sys,tempfile
from pathlib import Path
app=Path(sys.argv[1]).resolve()/'edge_year.py'
def call(text,folder):
 f=folder/'mark.json';f.write_text(text);return subprocess.run([sys.executable,str(app),str(f),'--json'],capture_output=True,text=True)
def case(mark,origin='US'):
 return {'case':'independent transcript','observations':[dict(id='a',manufacturer='Kodak',gauge_mm=16,origin=origin,mark=mark,attribution='carrier',source='independent transcription from Kodak table')]}
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for key,mark,years in [('US','circle triangle',[1923,1943,1963]),('US','O O O',[1928,1948]),('US','++',[1968]),('UK','+',[1929,1948,1969]),('CA','diamond circle',[1932,1943])]:
  v=call(json.dumps(case(mark,key)),d);r=json.loads(v.stdout)['results'][0];print(key,mark,r['years']);assert r['years']==years
 doc=case('++');doc['observations'][0]['evidence']=[dict(kind='acquisition',earliest=None,latest=1958,verified=True,source='independent archive receipt')]
 v=call(json.dumps(doc),d);r=json.loads(v.stdout)['results'][0];print('acquired by 1958:',r['status'],r['years']);assert r['status']=='evidence_conflict'
 raw=json.dumps(case('++')).replace('"mark": "++"','"mark": "++", "mark": "circle triangle"')
 v=call(raw,d);print('contradictory duplicate mark fields: return',v.returncode,'years',json.loads(v.stdout)['results'][0]['years'] if v.returncode==0 else v.stderr.strip())
