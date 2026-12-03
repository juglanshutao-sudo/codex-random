"""Replay compressed exports, compare four-connectivity, measure peak Linux RSS."""
import argparse
from collections import deque
import csv
import json
import os
from pathlib import Path
import resource
import runpy
import subprocess
import sys
import tempfile
import time
from xml.etree import ElementTree as ET

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIXED = ROOT/"samples/D00158_MB_4m_MLLW_1of11.bag"
VR = ROOT/"samples/D00158_MB_VR_MLLW_7of11.bag"


def rows(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dataset(path, height, width, mask=None):
    """Synthetic BAG 1.x test layer. Only the original's coordinate template is reused."""
    with h5py.File(FIXED) as original:
        xml = ET.fromstring(original["BAG_root/metadata"][:].tobytes().rstrip(b"\0"))
    geom = xml.find(".//{*}MD_Georectified")
    for dim in geom.findall(".//{*}MD_Dimension"):
        label = "".join(dim.find("{*}dimensionName").itertext())
        dim.find("{*}dimensionSize/{*}Integer").text = str(height if label=="row" else width)
    coords = geom.find(".//{*}coordinates")
    coords.text = f"472384,3873612 {472384+4*(width-1)},{3873612+4*(height-1)}"
    for tag in ("title","abstract","fileIdentifier"):
        for field in xml.findall(".//{*}"+tag+"/{*}CharacterString"):
            field.text = "Synthetic connectivity & density control"
    with h5py.File(path,"w") as f:
        group = f.create_group("BAG_root")
        group.create_dataset("metadata",data=np.frombuffer(ET.tostring(xml),dtype="S1"))
        for key in ("elevation","uncertainty"):
            value = -1 if key=="elevation" else 2
            d = group.create_dataset(key,shape=(height,width),dtype="<f4",chunks=(min(height,32),width),
                                     compression="gzip",fillvalue=1e6)
            if mask is None or key=="elevation":
                d[...] = value
            else:
                d[...] = np.where(mask,value,.5)


def worker():
    entry = Path(sys.argv[2]).resolve()
    sys.path.insert(0,str(entry.parent))
    sys.argv = [str(entry), *sys.argv[3:]]
    start = time.monotonic()
    runpy.run_path(str(entry),run_name="__main__")
    print(json.dumps(dict(seconds=round(time.monotonic()-start,3),
                          peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))


def measure(src, out, detail, entry=None, block=16):
    entry = entry or ROOT/"shoal.py"
    command = [sys.executable, str(Path(__file__).resolve()), "--worker", str(entry), str(src),
               "--out", str(out), "--threshold", "1" if src!=FIXED else "0", "--block", str(block)]
    if detail:
        command.extend(["--detail",detail])
    result = subprocess.run(command,capture_output=True,text=True,check=True)
    stats = json.loads(result.stdout.strip().splitlines()[-1])
    summaries = rows(out/"layers.csv")
    regions = rows(out/"regions.csv")
    assert sum(int(s["over_threshold"]) for s in summaries) == sum(int(r["nodes"]) for r in regions)
    stats.update(source=src.name,detail=detail or "V2 full",block=block,regions=len(regions),
                 nodes=sum(int(r["nodes"]) for r in regions),output_bytes=sum(p.stat().st_size for p in out.iterdir()))
    assert not any(p.name.startswith(".") for p in out.iterdir())
    return stats


def oracle(mask):
    """Independent slow per-node BFS used on adversarial and random small controls only."""
    points = set(map(tuple,np.argwhere(mask)))
    regions = []
    while points:
        start = min(points)
        points.remove(start)
        region = {start}
        queue = deque([start])
        while queue:
            r,c = queue.popleft()
            for q in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if q in points:
                    points.remove(q)
                    region.add(q)
                    queue.append(q)
        regions.append(region)
    return regions


def probe(previous):
    output = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        mask = np.random.default_rng(3192).random((54,79)) < .46
        # A long-lived merge: earlier row's four labels merge in stages below a block boundary.
        mask[:7,:] = False
        mask[0,:8:2]=True
        mask[1,:7]=[1,0,1,1,1,0,1]
        mask[2,:7]=[1,0,1,1,1,1,1]
        mask[3,:7]=True
        cliff=t/"synthetic-bridges.bag"
        dataset(cliff,*mask.shape,mask)
        gold=oracle(mask)
        output["oracle"]=[]
        for detail,block in (("full",3),("regions",1),("runs",7),("runs",31)):
            out=t/f"bridges-{detail}-{block}"
            result=measure(cliff,out,detail,block=block)
            observed=rows(out/"regions.csv")
            assert len(gold)==len(observed)
            for num,(points,reg) in enumerate(zip(gold,observed),1):
                seed=min(points)
                assert reg["region"]==f"parent.over_threshold.{num}" and int(reg["nodes"])==len(points)
                if detail!="full":
                    assert [int(reg[k]) for k in ("seed_row","seed_col")]==list(seed)
                    assert [int(reg[k]) for k in ("row_min","col_min","row_max","col_max")]==[
                        min(r for r,c in points),min(c for r,c in points),max(r for r,c in points),max(c for r,c in points)]
            actual={}
            if detail=="runs":
                for span in rows(out/"runs.csv"):
                    r=int(span["row"])
                    actual.setdefault(span["region"],set()).update((r,c) for c in range(int(span["col_start"]),int(span["col_stop"])))
            elif detail=="full":
                for node in rows(out/"nodes.csv"):
                    actual.setdefault(node["region"],set()).add((int(node["row"]),int(node["col"])))
            if detail!="regions":
                assert list(actual.values())==gold
            output["oracle"].append(result)
        output["dense"]=[]
        for height in (256,4096):
            width=1024
            path=t/f"synthetic-{height}x{width}.bag"
            dataset(path,height,width)
            result=measure(path,t/f"dense-{height}","regions")
            rec=rows(t/f"dense-{height}"/"regions.csv")[0]
            assert result["regions"]==1 and result["nodes"]==height*width
            assert [int(rec[k]) for k in ("row_min","col_min","row_max","col_max")]==[0,0,height-1,width-1]
            output["dense"].append(result)
        output["noaa_fixed"]=[]
        if previous:
            output["noaa_fixed"].append(measure(FIXED,t/"prior",None,previous))
        for detail in ("full","runs","regions"):
            result=measure(FIXED,t/detail,detail)
            assert result["nodes"]==175668
            output["noaa_fixed"].append(result)
        counts = [r["regions"] for r in output["noaa_fixed"]]
        assert len(set(counts))==1
        if previous:
            for f in (t/"prior").iterdir():
                other=t/"full"/f.name
                assert f.read_bytes()==other.read_bytes(), f.name
            output["noaa_full_equivalence"]="all six V2/V3 outputs byte-identical at threshold 0"
        output["method"]="Each scan ran in a fresh Linux process; ru_maxrss includes imported Python libraries and SQLite. Wall time includes native reads and all output writes."
    print(json.dumps(output,indent=2))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        worker()
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--previous",type=Path,help="optional preserved V2 shoal.py for comparison")
        probe(parser.parse_args().previous)
