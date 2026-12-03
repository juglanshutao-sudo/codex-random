import json,re,subprocess
from pathlib import Path
from xml.etree import ElementTree as E
N="{http://www.w3.org/2000/svg}"
def call(*args):
 r=subprocess.run(['python','counters.py',*map(str,args)],text=True,capture_output=True); assert r.returncode==0,r.stderr;return r.stdout
def texts(path):
 return [x.text for x in E.parse(path).iter(N+'text')]
folder=Path('/tmp/arts-f14-overflow')
call('start',7,7,'--side',3,'-o','/tmp/arts-f14-start.json')
call('finish','/tmp/arts-f14-start.json','-o','/tmp/arts-f14-finish.json')
call('card','/tmp/arts-f14-finish.json',folder)
for seed in (1,3):
 f=f'/tmp/arts-f14-seed{seed}.json'
 call('finish','examples/seven/exchange.json','--seed',seed,'-o',f)
 call('card',f,f'/tmp/arts-f14-seed{seed}')
for txt in texts(folder/'board.svg'):
 if '3 × 16' in txt or '最高格有' in txt:print(txt)
assert any('3 × 16' in x and '49' in x for x in texts(folder/'board.svg') if x)
for seed,contains in [(1,True),(3,False)]:
 p=Path(f'/tmp/arts-f14-seed{seed}');st=texts(p/'origins-1.svg');i=st.index('32')
 print('seed',seed,'32 origin row',st[i+1])
 assert ('o0.1' in st[i+1])==contains
small=Path('/tmp/arts-f14-two');call('card','examples/3x3-overflow.json',small)
print('two-counter edge',[x for x in texts(small/'board.svg') if '2 × 4' in str(x)])
start=Path('/tmp/arts-f14-five.json');capture=Path('/tmp/arts-f14-path.json')
call('start',5,5,'--side',3,'-o',start)
for w in (1,8,16):
 r=json.loads(call('reach',start,'o0.2',w))
 print('5x5 o0.2 ->',w,r['status'],r['destinations_seen'])
 assert (r['status']=='reachable')==(w==8)
 if w==8:
  call('reach',start,'o0.2',8,'--witness-only','-o',capture)
  print(call('verify',capture,'--complete').strip());print(call('tree',capture,r['final_counter']).strip())
  assert set(r['final_origins'])=={'o0.2','o2.0'}
limited=json.loads(call('reach',start,'o0.2',8,'--budget',1))
assert limited['status']=='budget_exhausted';print('one expansion',limited['status'],limited['next_weight'])
buried=json.loads(call('reach',capture,'o0.2',8))
assert buried['starting_counter']=='m1' and buried['witness']==json.loads(capture.read_text())
print('query already-merged original',buried['starting_counter'],'unchanged transcript',True)
over=json.loads(call('reach','/tmp/arts-f14-finish.json','o0.2',16))
print('no canonical finish',over['reason'],over['top_count'])
