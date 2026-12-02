from pathlib import Path
from tempfile import TemporaryDirectory
import json, re, subprocess, sys
import pexpect
root=Path(sys.argv[1]).resolve(); out=Path(__file__).parent
# Data transcribed from the ferry image before opening the code.
orders={'A':(2,5,4,5),'B':(4,9,3,4),'C':(8,14,6,8),'D':(12,19,4,6),'E':(16,23,7,10),'F':(21,28,4,7)}
def options(state,dice):
 wick,stock,fulfilled=state
 for step in sorted(set(dice)):
  stop=wick+step; before=stock+sum(dice)-step
  for key,(lo,hi,cost,reward) in [('-',(-1000,1000,0,0)),*orders.items()]:
   if key in fulfilled or not lo<=stop<=hi or before<cost: continue
   melted=min(1,before-cost); close=before-cost-melted
   yield (step,key),(stop,close,fulfilled|({key} if key!='-' else set())),(before,cost,melted,reward)
def total(s):
 rev=sum(orders[k][3] for k in s);fees=2*(6-len(s));return rev,fees,rev-fees
engine=[sys.executable,'-B',str(root/'wick.py')]
with TemporaryDirectory(dir=out) as tmp:
 dest=Path(tmp)/'new.json'; state=(0,2,set()); log=[]
 with pexpect.spawn(engine[0],engine[1:]+['play','ferry','--seed','9347','--save',str(dest)],encoding='utf8',timeout=5) as child:
  for n in range(1,7):
   child.expect(r'第 (\d+) 夜 · 骰 \[(\d+), (\d+)\] · 燃线 (\d+) · 结存 (\d+)'); data=tuple(map(int,child.match.groups()))
   assert data[0]==n and data[3:]==state[:2];pair=data[1:3]
   child.expect(' > ');assert '第 ' not in child.before
   # Choose the highest immediate payment; preserve the most wax when tied.
   choices=list(options(state,pair));choice,following,figures=max(choices,key=lambda o:(o[2][-1],o[1][1],o[1][0]))
   if n==1:
    child.sendline('7 X');child.expect('从上方可选项中输入');child.expect(' > ')
   child.sendline(f'{choice[0]} {choice[1]}');child.expect(r'记账 (\d+) (\S+) · 用蜡 (\d+) · 实熔 (\d+) · 结存 (\d+)')
   got=child.match.groups();assert (int(got[0]),got[1])==choice and tuple(map(int,got[2:]))==(figures[1],figures[2],following[1])
   print(n,pair,choice,'wick/deposit/cost/melt/close',following[0],*figures[:3],following[1]);state=following;log.append(choice)
  child.expect(pexpect.EOF);result=child.before
 receipts,fees,net=total(state[2]);assert f'收入 {receipts} − 违单 {fees} = 净收 {net}' in result
 record=json.loads(dest.read_text()); assert record['choices']==[list(m) for m in log]
 # Brute-force all feasible six-night branches; no code from the game is imported.
 def leaves(n,state):
  if n==6:
   yield total(state[2])[2];return
  for _,nxt,_ in options(state,record['dice'][n]): yield from leaves(n+1,nxt)
 nets=list(leaves(0,(0,2,set()))); opt=max(nets)
 replay=subprocess.check_output(engine+['replay',str(dest),'--ceiling'],text=True)
 assert f'净收 {net}' in replay and '事后上界（预知全部六夜骰串） '+str(opt) in replay
 print('receipts/fee/net',receipts,fees,net,'physical-move paths',len(nets),'clairvoyant ceiling',opt)
 # Six identical rolls and wait six times. Four orders never open, all six still attract the fee.
 extra={'shop':'ferry','dice':[[1,1]]*6,'choices':[[1,'-']]*6}; check=Path(tmp)/'low.json';check.write_text(json.dumps(extra))
 proc=subprocess.check_output(engine+['replay',str(check)],text=True);assert '收入 0 − 违单 12 = 净收 -12' in proc
 print('all waits and low rolls gave -12')
