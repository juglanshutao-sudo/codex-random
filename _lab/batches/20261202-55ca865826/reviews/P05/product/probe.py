from pathlib import Path
import struct,sys,subprocess,json
from collections import Counter
root=Path.cwd()
sys.path.insert(0,str(root))
from seamseed import HEADER,crc32c
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
def run(label,files):
 report=dest/(label+'.json')
 with report.open('w') as f: s=subprocess.run([sys.executable,'seamseed.py','--format','json',*files],stdout=f)
 d=json.loads(report.read_text());print(label,s.returncode,len(d['records']),sum(x['samples'] for x in d['records']),d['event_counts'],d['file_problems'],[(r['coverage_status'],r['issues']) for r in d['records'][:2]],[(e['kind'],e.get('duration_ns')) for e in d['events'][:2]])
run('observed',['data/ge-wlf.ms3'])
run('bad',['demo/scenarios/bad-crc.ms3'])
h=list(HEADER.unpack(Path('data/ge-wlf.ms3').read_bytes()[:40]))
orig=Path('data/ge-wlf.ms3').read_bytes();sid=orig[40:40+h[14]]
def write(n,payload,ns,rate):
 v=h.copy();v[3]=ns;v[9]=3;v[10]=rate;v[11]=n;v[12]=0;v[15]=0;v[16]=len(payload)
 b=HEADER.pack(*v)+sid+payload
 return b[:28]+struct.pack('<I',crc32c(b))+b[32:]
f=dest/'impossible.ms3';f.write_bytes(write(1200,bytes(4),0,20));run('length',[f])
f=dest/'nested.ms3';f.write_bytes(write(2,bytes(8),0,1)+write(1,bytes(4),500000000,1e8));run('contained',[f])
