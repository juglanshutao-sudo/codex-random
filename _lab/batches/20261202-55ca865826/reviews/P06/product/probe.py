from pathlib import Path
import json,csv,sys,subprocess
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def run(tag,args):
 out=dest/(tag+'.csv')
 with out.open('w') as f:s=subprocess.run([sys.executable,'gage.py',*args,'--zone','America/New_York'],stdout=f,capture_output=False,stderr=subprocess.PIPE,text=True)
 with out.open() as f:rows=list(csv.DictReader(f))
 print(tag,s.returncode,len(rows),s.stderr.strip(), {k:rows[0].get(k) for k in ['utc','changes','window_slots','missing','present','off_grid']} if rows else '')
 return rows
d=json.loads(Path('data/fall-window.geojson').read_text())
window=['--minutes','15','--start','2024-11-03T04:00:00Z','--end','2024-11-03T09:00:01Z']
run('real',['coverage','data/fall-window.geojson',*window])
rows=run('diff',['diff','data/fall-window.geojson','data/SYNTHETIC-after.geojson'])
print('changes',[(r['utc'],r['changes']) for r in rows])
d['features']=d['features'][-1:];d['numberMatched']=21;d['numberReturned']=1;d['links'].append({'rel':'prev','href':'https://example.org/previous'})
f=dest/'last-page.geojson';f.write_text(json.dumps(d));run('partial',['coverage',f,*window]);run('false_removed',['diff','data/fall-window.geojson',f])
