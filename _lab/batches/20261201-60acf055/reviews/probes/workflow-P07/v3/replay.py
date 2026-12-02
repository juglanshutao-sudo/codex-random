import csv,hashlib,io,subprocess,zipfile
from pathlib import Path
s=Path('/workspace/review60/V3-P07')
for i,target in enumerate(['6.3499996','.0000001','6.123456789012345678901234567890']):
 p=Path(str(i)); p.mkdir()
 def run(infile,t,out):
  subprocess.run(['python','-B',s/'catchcan.py',infile,'--target-mm',t,'--save',out],check=True,stdout=subprocess.DEVNULL)
 first=p/'first.zip'; repeat=p/'repeat.zip'
 run(s/'examples/cr660-reconstruction.csv',target,first)
 with zipfile.ZipFile(first) as z:
  z.extractall(p)
  targets={r['target_mm'] for r in csv.DictReader(io.StringIO(z.read('summary.csv').decode()))}
 new,=targets
 run(p/'source.csv',new,repeat)
 assert first.read_bytes()==repeat.read_bytes()
 print(target,new,hashlib.sha256(first.read_bytes()).hexdigest())
