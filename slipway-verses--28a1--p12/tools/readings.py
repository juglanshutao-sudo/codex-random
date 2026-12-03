"""Reproduce the bias-challenging and fixed-seed editorial sample, including the three variations."""
from pathlib import Path
import json, random
root=Path(__file__).resolve().parents[1]
d=json.loads((root/"corpus.json").read_text())
r=random.Random(1795)
sets=[("交错",["141414","414141","232323","323232","123412","432143"]),
      ("抽读",["".join(str(r.randrange(1,5)) for _ in range(6)) for _ in range(6)]),
      ("编选",["122211","122212","122213"])]
for label,codes in sets:
    for code in codes:
        print(label,code)
        print("\n".join(d["leaves"][int(k)-1]["lines"][i] for i,k in enumerate(code)))
        print()
