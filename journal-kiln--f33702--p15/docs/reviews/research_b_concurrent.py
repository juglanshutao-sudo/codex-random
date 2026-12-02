# Adapted from the first independent review by /root/p11.
from research_b_probe import run,cli,d
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,subprocess,math,json,os,signal
from collections import Counter

p=d/'concurrent.jk';p.unlink(missing_ok=True)
assert run('append',p,[['set','initial','✓']])[0]==0
def worker(w):
 for i in range(7):
  k=f'{w}.{i}'
  ops=[['set',k,'first'],['set',k,'saved'],['set','hot',k],['set','hot-shadow',k]]
  if i:ops.append(['del',f'{w}.{i-1}'])
  assert run('append',p,ops)[0]==0
def compact():
 for _ in range(9):assert run('compact',p)[0]==0
def reader():
 for _ in range(12):
  code,db=run('inspect',p);assert code==0
  s=db['state'];assert s.get('hot')==s.get('hot-shadow')
  for worker in range(5):assert sum(k.startswith(str(worker)+'.') for k in s)<=1
with ThreadPoolExecutor(7) as t:
 futures=[t.submit(worker,i) for i in range(5)]+[t.submit(compact),t.submit(reader)]
 for f in futures:f.result()
code,db=run('inspect',p);s=db['state'];assert code==0 and len(s)==8 and s['hot']==s['hot-shadow']
assert all(s.get(str(w)+'.6')=='saved' for w in range(5))
print('35 actual CLI batch writers, 9 CLI compactions and 12 CLI inspections preserved full grouped updates; 8 keys on independent reopen.')
p=d/'damage.jk';p.unlink(missing_ok=True)
boundaries=[]
for ops in [[['set','first','a']],[['del','first'],['set','middle','b']],[['set','last','c']]]:
 assert run('append',p,ops)[0]==0;boundaries.append(p.stat().st_size)
raw=p.read_bytes();p.write_bytes(raw[:-9])
code,db=run('inspect',p)
assert (code,db['valid_end'],db['state'])==(3,boundaries[1],{'middle':'b'})
assert run('repair',p)[0]==0 and p.read_bytes()==raw[:boundaries[1]]
for how in ['middle payload bit','middle committed frame deletion','last full marker damage']:
 if how=='middle payload bit':
  b=bytearray(raw);b[boundaries[0]+28]^=1;cut=boundaries[0];snap={'first':'a'}
 elif how=='middle committed frame deletion':
  b=raw[:boundaries[0]]+raw[boundaries[1]:];cut=boundaries[0];snap={'first':'a'}
 else:
  b=raw[:-1]+bytes([raw[-1]^1]);cut=boundaries[1];snap={'middle':'b'}
 p.write_bytes(b);code,db=run('inspect',p);assert (code,db['valid_end'],db['state'])==(4,cut,snap)
 for act in ['repair','compact','append']:
  assert run(act,p,[['set','new','x']] if act=='append' else None)[0]==2 and p.read_bytes()==b
print('Ordinary shortened last marker repaired to exact previous bytes; middle CRC corruption, removed middle frame and full bad final marker all blocked three mutators and retained prefixes.')
p=d/'replace.jk';p.unlink(missing_ok=True)
for i in range(6):assert run('append',p,[['set','same',str(i)],['set','fixed','♥']])[0]==0
orig=p.read_bytes()
child="""
from pathlib import Path
import sys,os,signal
sys.path.insert(0,sys.argv[1])
import kiln
real=os.replace
def instrument(src,dst):
    if sys.argv[3]=='after':real(src,dst)
    print('at-'+sys.argv[3],flush=True)
    signal.pause()
    if sys.argv[3]=='before':real(src,dst)
os.replace=instrument
kiln.compact(Path(sys.argv[2]))
"""
for phase in ['before','after']:
 p.write_bytes(orig)
 childp=subprocess.Popen([sys.executable,'-B','-c',child,str(cli.parent),str(p),phase],stdout=subprocess.PIPE,text=True)
 assert childp.stdout.readline().strip()=='at-'+phase
 childp.kill();assert childp.wait(timeout=4)==-signal.SIGKILL
 code,db=run('inspect',p);assert code==0 and db['state']=={'same':'5','fixed':'♥'}
 if phase=='before':assert p.read_bytes()==orig
 else:assert p.stat().st_size<len(orig) and len(db['boundaries'])==1
 assert run('append',p,[['set','reopened','yes']])[0]==0
 assert run('inspect',p)[1]['state']['reopened']=='yes'
 print('SIGKILL',phase,'real atomic replace:',len(db['boundaries']),'visible commits, reopen and append passed')
