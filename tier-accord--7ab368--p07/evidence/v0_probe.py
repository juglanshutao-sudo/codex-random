"""Feasibility experiment: compare annotation value and shared end-time separately."""
from pathlib import Path
from xml.etree import ElementTree as X
import json

root = Path(__file__).resolve().parents[1] / "examples"
def project(side):
    doc = X.parse(root / (side + ".eaf"))
    return {"text": doc.find(".//*[@ANNOTATION_ID='a1']/ANNOTATION_VALUE").text,
            "end_ms": int(doc.find(".//*[@TIME_SLOT_ID='ts2']").get("TIME_VALUE"))}

rows = [project(side) for side in ("base","A","B")]
for f in rows[0]:
    base, a, b = [r[f] for r in rows]
    outcome = b if a == base else a if b in (base,a) else "REVIEW"
    print(json.dumps(dict(field=f, base=base, A=a, B=b, outcome=outcome)))
