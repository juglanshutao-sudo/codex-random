"""Reproduce boundary-trials.json. Run from any directory."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from growth import MASKS,grow

rows=[]
for apron in (0,16):
    for mask in MASKS:
        r=grow(73,mask,1700,68000,apron=apron)
        rows.append({"apron":apron,**{k:r[k] for k in ("mask","target","budget","status","attempts","walk_steps","fates")}})
print(json.dumps(rows,indent=2))
