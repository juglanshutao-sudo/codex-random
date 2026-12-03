import json, subprocess, tempfile
from pathlib import Path
data={"reaches":dict(zip("abcd",[100,1,100,4])),"barriers":[dict(id=i,a=a,b=b,cost=1,passage=0) for i,(a,b) in zip(['left','right','distractor'],zip('abc','bcd'))],"budget":2}
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'case.json';p.write_text(json.dumps(data))
    r=subprocess.run(['python3','-B','plan.py',str(p),'--verify'],capture_output=True,text=True,check=True)
    ans=json.loads(r.stdout)
    print('equal-cost chain',ans['greedy']['ids'],ans['exact']['ids'],ans['lost_gain_fraction'])
    print('independent component sums',sum(w*w for w in [100,1,100,4]),100**2+105**2,201**2+4**2,'lost',(40417-21025)/(40417-20017))
    data['reaches']={'a':1,'b':10**16}
    data['barriers']=[dict(id='open',a='a',b='b',cost=1,passage=0)]
    data['budget']=1;p.write_text(json.dumps(data))
    ans=json.loads(subprocess.check_output(['python3','-B','plan.py',str(p),'--verify']))
    print('weight imbalance',ans)
    print('exact gain',200*10**16/(10**16+1)**2)
