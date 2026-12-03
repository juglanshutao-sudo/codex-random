"""For a solid rectangle the column tree has a top connector and vertical chains."""
import json
import subprocess

code="const P=require('./phase');const r=P.run(JSON.parse(process.argv[1]),'column');console.log(JSON.stringify([r.data.wrapped,r.scan.estimate,r.scanScore.wrong]));"
def w(x):return (x+128)%256-128
for seed in [12,345,817]:
    width,height=21,15
    obs,actual,nwrong=json.loads(subprocess.check_output(['node','-e',code,json.dumps(dict(seed=seed,width=width,height=height,amplitude=130,step=256))]))
    est=[obs[0]]
    for i in range(1,len(obs)):
        prev=i-1 if i<width else i-width
        est.append(est[prev]+w(obs[i]-obs[prev]))
    assert est==actual
    print(seed, "direct top-row/vertical paths matched", len(est),"points; wrong", nwrong)
