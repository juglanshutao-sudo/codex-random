"""Construct a 4-vertex family and compare the planner with a hand-counted oracle."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

for m in (5, 10, 100, 1000):
    nodes = 'ABCD'
    river = {'budget':2, 'reaches':dict(zip(nodes,(m,1,m,2))),
             'barriers':[dict(id=a+b, a=a, b=b, passage=0, cost=1) for a,b in zip(nodes,nodes[1:])]}
    with tempfile.TemporaryDirectory() as d:
        j = Path(d)/'tree.json'
        j.write_text(json.dumps(river))
        r = json.loads(subprocess.check_output([sys.executable,sys.argv[1],str(j),'--verify']))
    hand_loss = 1 - (3*m+2)/(m*m+2*m)
    assert abs(hand_loss-r['lost_gain_fraction']) < 5.1e-10
    print(m, 'optimal',r['exact']['ids'],'greedy',[s['id'] for s in r['greedy_steps']], 'loss',r['lost_gain_fraction'],'hand',round(hand_loss,9))
