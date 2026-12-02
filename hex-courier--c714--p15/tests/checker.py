"""Compare two implementations across every chart and challenge altered packets."""
import copy
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root))
from verify import charts, verify

campaign = charts()
packets = json.loads(subprocess.check_output(["node", "-e", """
const R=require('./engine');
console.log(JSON.stringify(require('./levels').map(l=>{
  const certificate=R.solve(l);
  return {format:'hex-courier/1', chart:l.id, actions:certificate.witness, certificate};
})));
"""], cwd=root))
for packet in packets:
    print(json.dumps(verify(packet,campaign)))
partial = copy.deepcopy(packets[0])
partial["actions"] = partial["actions"][:2]
assert not verify(partial,campaign)["delivered"]
for corruption in ("length","layer","witness","route","type","fraction"):
    packet=copy.deepcopy(packets[0])
    proof=packet["certificate"]
    if corruption=="length": proof["minimum"]+=1
    if corruption=="layer": proof["exhaustedLayers"][0]+=1
    if corruption=="witness": proof["witness"][-1]="WAIT"
    if corruption=="route": packet["actions"].append("WAIT")
    if corruption=="type": proof["exhaustedLayers"][0]=True
    if corruption=="fraction": proof["minimum"]+=0.5
    try:
        verify(packet,campaign)
    except ValueError as exc:
        print("Rejected",corruption,"-",exc)
    else:
        raise AssertionError(f"accepted {corruption}")

numeric = copy.deepcopy(packets[0])
numeric["certificate"]["minimum"] = float(numeric["certificate"]["minimum"])
assert verify(numeric,campaign)["minimum"] == 7
print("Accepted mathematically integral JSON number 7.0.")
