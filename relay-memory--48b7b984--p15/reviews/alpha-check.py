"""Indistinguishable present scalar output with distinct future response. Direct CLI plus bit oracle."""
import csv,json,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction as F
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)
    for tag,drive in [("narrow",[-1,3,2,3]),("wide",[-1,4,"1/2",2,3])]:
        spec={"title":tag,"relays":[{"id":"a","beta":0,"alpha":4,"weight":1},{"id":"b","beta":1,"alpha":3,"weight":1}],"drive":drive}
        src=path/(tag+".json");src.write_text(json.dumps(spec))
        subprocess.run([sys.executable,"-B","relay.py",src,path/tag],check=True,stdout=subprocess.DEVNULL)
        rows=list(csv.DictReader((path/tag/"endpoints.csv").open()))
        bits=[0,0]
        for h,row in zip(map(F,drive),rows):
            bits=[int(h>=hi) if h<=lo or h>=hi else old for old,(lo,hi) in zip(bits,[(0,4),(1,3)])]
            assert row["bits"]=="".join(str(v) for v in bits)
        print(tag,[(z["field"],z["bits"],z["M"]) for z in rows[-2:]])
