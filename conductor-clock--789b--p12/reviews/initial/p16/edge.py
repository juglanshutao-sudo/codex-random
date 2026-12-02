import tempfile
import json,csv,struct,sys,subprocess
from fractions import Fraction
from pathlib import Path
def ev(delta,data):
    out = [delta & 127]
    while delta >= 128:
        delta >>= 7
        out.append(128 | (delta & 127))
    return bytes(reversed(out))+data
def meta(delta,kind,data): return ev(delta,bytes((255,kind,len(data)))+data)
def tempo(delta,us): return meta(delta,81,us.to_bytes(3,'big'))
def end(delta): return meta(delta,47,b'')
def track(data): return b'MTrk'+struct.pack('>I',len(data))+data
t1=tempo(0,450000)+tempo(333,999999)+tempo(0,700000)+end(999)
ticks=[0,332,333,334,662,999]
marks=['start','turn, "left"', 'edit\nsecond line','after','slow','end']
t2=bytearray()
for i,(tick,mark) in enumerate(zip(ticks,marks)):
    t2 += meta(tick-(ticks[i-1] if i else 0),6,mark.encode())
t2 += end(0)
work = tempfile.TemporaryDirectory()
workdir = Path(work.name)
p = workdir / 'seam.mid'
p.write_bytes(b'MThd'+struct.pack('>IHHH',6,1,2,333)+track(t1)+track(t2))
def run(*args):
    return subprocess.run([sys.executable,'conductor.py',*args],text=True,capture_output=True,check=True).stdout
options=['--rate','59.94df','--start','00:09:59;59']
out=workdir / 'seam.json'
run('export',str(p),*options,'--format','json','--out',str(out))
print(run('audit',str(p),str(out)).strip())
csvout=workdir / 'seam.csv'
run('export',str(p),*options,'--out',str(csvout))
with csvout.open(newline='') as fp: csvrows=list(csv.DictReader(fp))
def seconds(t): return Fraction(450000*min(t,333)+700000*max(0,t-333),333_000_000)
def frame(t): return int(seconds(t)*Fraction(60000,1001))
for tick, mark, row, csvrow in zip(ticks,marks,json.loads(out.read_text())['rows'], csvrows,strict=True):
    assert row['text']==csvrow['text']==mark and Fraction(row['seconds'])==seconds(tick)
    assert row['elapsed_frame']==frame(tick)
    locate=json.loads(run('locate',str(p),row['timecode'],*options))
    exact=[t for t in range(1333) if frame(t)==frame(tick)]
    assert locate['file_ticks_in_frame']==[exact[0],exact[-1]]
    assert [c['tick'] for c in locate['cues']]==[t for t in ticks if frame(t)==frame(tick)]
print("6 handwritten cues; 1333 integer tick oracle; embedded newline and CSV quote, shared tick tempo changes and ten minute crossing verified")
