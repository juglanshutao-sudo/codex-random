"""Send balanced and unbalanced JSON number tokens without a host-number round trip."""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

balanced=("0.10000000000000001","0.20000000000000002","-0.30000000000000003")
unbalanced=("0.10000000000000001","-0.1")
ok=True
with TemporaryDirectory() as t:
    root=Path(t)
    for name,dd,expected in [("balanced",balanced,"relative"),("unbalanced",unbalanced,"infeasible")]:
        source=root/(name+".json"); result=root/(name+".result.json")
        nodes=",".join('{"id":"n%d","demand":%s}'%(i,v) for i,v in enumerate(dd))
        edges=[{"id":f"p{i}","from":f"n{i}","to":f"n{i+1}","r":1} for i in range(len(dd)-1)]
        source.write_text('{"nodes":['+nodes+'],"edges":'+json.dumps(edges)+'}')
        run=subprocess.run([sys.executable,"loop_head.py",str(source),"--json",str(result)],capture_output=True)
        assert run.returncode==2
        c=json.loads(result.read_text())["components"][0]; actual=c["status"]
        print(name,"input sum",sum(map(Decimal,dd)),"exported sum",c["total_demand_L_s"],"expected",expected,"actual",actual)
        ok &= (expected==actual)
sys.exit(0 if ok else 1)
