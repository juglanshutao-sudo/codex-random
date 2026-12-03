"""Run from frozen project root; independent fraction rounding and native format checks."""
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
import struct
import subprocess
import sys

rng = Random(908)
def choose(x, precision, mode):
    scaled = x * 2**(precision-1)
    if scaled.denominator==1:
        return x
    idx = round(scaled) if mode=="nearest" else (int(scaled) | 1)
    return F(idx,2**(precision-1))

queries = 0
for g,p,q in [(12,9,10),(18,4,7),(199,23,24),(235,106,110),(256,255,256)]:
    for mode in ("nearest","odd"):
        for cell in (0,2**(p-1)-1,rng.randrange(2**(p-1))):
            args = [sys.executable,"-B","relay.py","locate","--grid-bits",str(g),
                    "--p",str(p),"--q",str(q),"--via",mode]
            rec = json.loads(subprocess.check_output([*args,"--cell",str(cell)]))
            interval = rec["interval"]
            if interval:
                ticks = [interval["first_tick"]-1,interval["first_tick"],
                         interval["last_tick"],interval["last_tick"]+1]
            else:
                ticks = [rec["midpoint_tick"]-1,rec["midpoint_tick"],rec["midpoint_tick"]+1]
            for tick in ticks:
                x=F(tick,2**g)
                direct=choose(x,p,"nearest")
                delta=(choose(choose(x,q,mode),p,"nearest")-direct)*2**(p-1)
                query=json.loads(subprocess.check_output([*args,"--x",str(x)]))
                assert query["query"]["signed_ulp"]==delta
                assert query["inside_interval"]==bool(delta)
                queries+=1
print("independent endpoint/outside checks",queries,"largest g",256)
seen = []
for line in Path("examples/binary32-to-binary16.jsonl").read_text().splitlines():
    r=json.loads(line)
    x=float(F(r["x"]))
    assert F.from_float(x)==F(r["x"])
    mid=struct.unpack(">f",struct.pack(">f",x))[0]
    for key,typ,value in (("source_binary64","d",x),("middle_binary32","f",mid),
                          ("direct_binary16","e",x),("via_binary16","e",mid)):
        assert "0x"+struct.pack(">"+typ,value).hex()==r[key]
    seen.append(r["signed_ulp"])
print("native packing checked",len(seen),"fixtures; signed ULP",sorted(set(seen)))
