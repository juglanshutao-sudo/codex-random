"""Reopen a zero-row receipt, verify independent SHA-256 and deliberate evidence mismatch."""
import csv,io,json,hashlib,subprocess,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True)
src=Path('data/salmon-20240120.geojson')
base=['--zone','America/Boise','--minutes','240','--anchor','2024-01-19T08:15:00Z','--start','2024-01-20T07:00:00Z','--end','2024-01-21T07:00:00Z','--expect-series','USGS-13306370','001a62db639c455cacfdff8202e1e88f','00060','00011']
data=json.loads(src.read_text())['features']; print('source UTC times',[f['properties']['time'] for f in data])
def audit(report,flag):
    receipt=out/(report+'.json'); target=out/(report+'.csv')
    with target.open('wb') as f:subprocess.run([sys.executable,'gage.py','coverage',src,*base,*flag,'--report',report,'--receipt',receipt],stdout=f,check=True)
    with target.open() as f:rows=list(csv.DictReader(f))
    d=json.loads(receipt.read_text())
    assert d['csv_sha256']==hashlib.sha256(target.read_bytes()).hexdigest() and d['sha256']==hashlib.sha256(src.read_bytes()).hexdigest()
    return rows,receipt,target
rows,_,_=audit('days',['--approval','Provisional'])
print('actual with filter',{k:rows[0][k] for k in ['present','qualifying','excluded_by_filter','missing']})
assert [int(rows[0][k]) for k in ['present','qualifying','excluded_by_filter','missing']]==[6,0,6,0]
rows,receipt,target=audit('gaps',[]);assert rows==[]
renamed=out/'renamed.geojson';renamed.write_bytes(src.read_bytes())
cmd=[sys.executable,'tools/replay_receipt.py',receipt,renamed]
p=subprocess.run(cmd,capture_output=True);assert p.returncode==0 and p.stdout==target.read_bytes()
print('empty gaps replay',p.returncode,p.stderr.decode().strip())
renamed.write_bytes(src.read_bytes()+b'\n')
p=subprocess.run(cmd,capture_output=True);assert p.returncode==2 and not p.stdout
print('modified source',p.returncode,p.stderr.decode().strip())
