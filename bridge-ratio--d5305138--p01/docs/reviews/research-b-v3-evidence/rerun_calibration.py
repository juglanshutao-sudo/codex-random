import csv,json,subprocess,sys,time
from pathlib import Path
p=Path('docs/reviews/research-b-v3-evidence');runs=[]
for inp in [Path('evidence/calibration/pure/input.json')]+sorted(Path('evidence/calibration').glob('out-*/input.json')):
 name=inp.parent.name;out=p/'calibration'/name;cmd=[sys.executable,'-m','bridge_ratio','calibration',str(inp),'--out',str(out)];t=time.perf_counter();r=subprocess.run(cmd,text=True,capture_output=True);(p/(name+'.stdout.txt')).write_text(r.stdout);(p/(name+'.stderr.txt')).write_text(r.stderr);runs.append({'command':cmd,'returncode':r.returncode,'elapsed_seconds':time.perf_counter()-t});assert r.returncode==0,r.stderr
 for file in ('input.json','case.json','distribution.csv'):assert (inp.parent/file).read_bytes()==(out/file).read_bytes(),(name,file)
 result=json.loads((out/'case.json').read_text());rows=list(csv.DictReader((out/'distribution.csv').open()));assert len(rows)==201;assert float(rows[5]['resistance_ohm'])==result['intervals_ohm']['mc'][0];assert float(rows[195]['resistance_ohm'])==result['intervals_ohm']['mc'][1]
 print(json.dumps({'name':name,'three_files_identical':True,'mc_calls':result['mc_calls'],'reference_calls':result['reference_calls'],'mass':result['reference']['mc']['mass'],'band':result['reference']['mc']['band']}))
(p/'calibration-commands.json').write_text(json.dumps(runs,indent=2)+'\n');print('ALL SEVEN CALIBRATION CLI REPRODUCTIONS PASS')
