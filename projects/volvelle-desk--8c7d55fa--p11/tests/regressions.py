"""Exercise damaged output and long/dense authoring against external expectations."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from layout import build_pages
from proof import verify
from volvelle import validate


def generate(design, folder):
    validate(design)
    build_pages(design,folder)


def run():
    source=json.loads((ROOT/"examples/cabinet.json").read_text())
    records=[]
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        for n in (3,12,16):
            d=copy.deepcopy(source)
            d["entries"]=[{"key":f"B{i:02d}","value":f"{i:02d}"} for i in range(1,n+1)]
            generate(d,folder)
            rows=verify(folder,d)
            assert len(rows)==n and all(r["passed"] for r in rows)
            assert all(abs(r["turn_deg"]-(-i*360/n)%360)<0.0002 for i,r in enumerate(rows))
            records.append(dict(case="short-bin-labels",count=n,min_selected=min(r["selected_margin_mm"] for r in rows)))
        d=copy.deepcopy(source)
        d["entries"][7]["value"]="蓝匣三号 夹层背面"
        generate(d,folder)
        values=ET.parse(folder/"wheel.svg").find(".//*[@id='value-8']")
        assert len(values)==3,"须有档号与两行完整的格位文字"
        rows=verify(folder,d)
        assert all(row["passed"] for row in rows)
        records.append(dict(case="long-label",printed=[ch.get("aria-label") for ch in values],margin=rows[7]["selected_margin_mm"]))
        generate(source,folder)
        original=(folder/"wheel.svg").read_bytes()
        tree=ET.fromstring(original)
        tree.find(".//*[@id='value-2']").set("transform","rotate(0 105 138)")
        ET.ElementTree(tree).write(folder/"wheel.svg",encoding="utf-8")
        r=verify(folder,source)
        assert r[0]["foreign_rows"]==[2] and not r[0]["passed"] and not r[1]["passed"]
        records.append(dict(case="misregistered-row",affected=[v["position"] for v in r if not v["passed"]],wrong_visible=r[0]["foreign_rows"]))
        tree=ET.fromstring(original)
        ET.SubElement(tree,"{http://www.w3.org/2000/svg}circle",cx="105",cy="88",r="2.4",fill="#000")
        ET.ElementTree(tree).write(folder/"wheel.svg",encoding="utf-8")
        r=verify(folder,source)
        assert not r[0]["passed"],"无所属分组的额外印墨必须被识别"
        records.append(dict(case="foreign-unlabelled-ink",margin=r[0]["other_ink_margin_mm"]))
        (folder/"wheel.svg").write_bytes(original)
        tree=ET.parse(folder/"face.svg")
        tree.find(".//*[@id='aperture']").set("points","104,98 104,77 106,77 106,98")
        tree.write(folder/"face.svg",encoding="utf-8")
        r=verify(folder,source)
        assert all(not row["passed"] and row["selected_margin_mm"]<0 for row in r)
        records.append(dict(case="2mm-aperture",affected=[v["position"] for v in r if not v["passed"]]))
    print(json.dumps(records,indent=2,ensure_ascii=False))


if __name__=="__main__":
    run()
