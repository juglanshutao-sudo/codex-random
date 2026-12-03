"""Independent bottom-up oracle; does not call production transition/search."""
from itertools import product
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
node="""
const q=require('./engine'), all=[];
for(let n=0;n<18;n++) {
 const d=[n%2,Math.floor(n/2)%3,Math.floor(n/6)];
 for(let ban=-1;ban<3;ban++)
  for(const own of [false,true]) for(const other of [false,true])
   all.push([n,ban,own,other,q.options(d,ban,own,other)]);
}
console.log(JSON.stringify(all));
"""
actual=json.loads(subprocess.check_output(['node','-e',node],cwd=root))
table={}
values={}
actions=0
for n in reversed(range(18)):
    for banned,own,other in product(range(-1,3),[False,True],[False,True]):
        choices={}
        for wheel,increment in enumerate((1,2,6)):
            if wheel==banned:
                continue
            end=n+increment
            # Crossed multiples of 2, 6 and 18 correspond to wrapped digits.
            points=sum(k+1 for k,period in enumerate((2,6,18))
                       if k>=wheel and n//period!=end//period)
            for lock in ([-1,0,1,2] if own and end<18 else [-1]):
                choices[wheel,lock]=(points if end>=18 else
                                     points-values[end,lock,other,own and lock<0])
        state=n,banned,own,other
        table[state]=choices
        values[state]=max(choices.values())
        actions+=len(choices)
for n,ban,own,other,rows in actual:
    got={(item['wheel'],item['seal']):item['value'] for item in rows}
    assert got==table[n,ban,own,other],(n,ban,own,other,got,table[n,ban,own,other])
print(f'{len(actual)} configurations, {actions} action values agree with independent bottom-up table.')
for n in [1,0,9,3]:
    ev=table[n,-1,True,True]
    value=max(ev.values())
    print(f'Opening {(n%2,n//2%3,n//6)}: value {value:+}; best {[move for move in ev if ev[move]==value]}')
