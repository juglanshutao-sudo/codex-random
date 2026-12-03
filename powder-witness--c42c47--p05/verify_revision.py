"""Full-session sensitivity comparison, fonts, V1 portability, and disputed owners."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import warnings

from core import Line, match
from powder import run
from sensitivity import compare

base=Path(__file__).resolve().parent


def records(path):
    with path.open(encoding="utf-8") as fp:
        return list(csv.DictReader(fp))


def positions(rows):
    return {(r["observed_id"],r["phase"],r["hkl"]):r for r in rows if r["hkl"]}


def bytes_match(a,b):
    for child in a.rglob("*"):
        if child.is_file():
            assert child.read_bytes()==(b/child.relative_to(a)).read_bytes(),child.name


def load_config(root, initial):
    cfg=json.loads((base/initial).read_text())
    origin=(base/initial).parent
    cfg["peaks"]=str(origin/cfg["peaks"])
    for candidate in cfg["candidates"]:
        candidate["cif"]=str(origin/candidate["cif"])
    return cfg


warnings.filterwarnings("error",message=r"Glyph .* missing from font")
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    paired=root/"paired"
    run(base/"examples/review.json",paired,{})
    run(paired/"session.json",root/"replay",{})
    bytes_match(paired,root/"replay")
    print("PASS mixed Chinese/Latin/Greek titles and phase names, zero glyph warnings; portable bundle byte-identical")
    long_cfg=load_config(root, "examples/review.json")
    identifiers=["CaCO3_Calcite_COD9009668_CuKa_295K_BatchA",
                 "SiO2_Quartz_COD5000035_CuKa_295K_BatchB",
                 "CaCO3_Calcite_COD9999999_CuKa_295K_BatchA"]
    for candidate, identifier in zip(long_cfg["candidates"], identifiers):
        candidate["name"] = identifier
    (root/"long.json").write_text(json.dumps(long_cfg))
    run(root/"long.json", root/"long", {})
    key=records(root/"long/phase-key.csv")
    assert [row["phase"] for row in key] == identifiers
    assert len({row["printed_label"] for row in key}) == 3
    assert all(row["printed_label"].startswith(f"[{i}]") for i,row in enumerate(key,1))
    print("PASS three long identifiers, including identical edges, retain distinct keys")
    original=run(base/"demo/session.json",root/"v1",{})
    assert original==json.loads((base/"demo/summary.json").read_text())
    for file in ("peaks.csv","reflections.csv","outside.csv","summary.json"):
        assert (root/"v1"/file).read_bytes()==(base/"demo"/file).read_bytes()
    print("PASS frozen V1 session reopens, 4 numeric outputs identical to archived bytes")
    cfg=load_config(root,"examples/review.json")
    params=[("容差对照","tolerance",cfg.pop("compare_tolerance"),{12,13}),
            ("零偏对照","offset",cfg.pop("compare_offset"),{2,12,13})]
    basic=root/"no-compare.json"
    basic.write_text(json.dumps(cfg))
    diffs=records(paired/"sensitivity-pairs.csv")
    peak_summaries=records(paired/"sensitivity-peaks.csv")
    for i,(name,key,value,expected) in enumerate(params):
        independent=root/f"independent-{i}"
        run(basic,independent,{key:value})
        pred_by_run=[]
        selected_by_run=[]
        for folder in (paired,independent):
            pred_by_run.append({(r["phase"],r["hkl"]):r for r in records(folder/"reflections.csv")})
            selected_by_run.append(positions(records(folder/"peaks.csv")))
        rows=[r for r in diffs if r["scenario"]==name]
        changes={int(r["observed_id"]) for r in peak_summaries if r["scenario"]==name and r["evidence"]=="changed"}
        assert changes==expected
        assert {(r["observed_id"],r["phase"],r["hkl"]) for r in rows}==selected_by_run[0].keys() | selected_by_run[1].keys()
        for r in rows:
            family=(r["phase"],r["hkl"])
            pair=(r["observed_id"],*family)
            for prefix,peaks,models in zip(("base","test"),selected_by_run,pred_by_run):
                obs=peaks.get(pair)
                assert r[prefix+"_role"]==(obs["relation"] if obs else "none")
                model=models.get(family)
                if model:
                    assert abs(float(r[prefix+"_model"])-float(model["two_theta_with_offset"]))<1e-6
                    delta=float(r["two_theta"])-float(model["two_theta_with_offset"])
                    assert abs(float(r[prefix+"_delta"])-delta)<1.1e-6
        print(f"PASS {key}={value:g} changed {sorted(changes)}; {len(rows)} eligible union edges verified against two full runs")
    for key in ("compare_tolerance","compare_offset"):
        try:
            run(basic,root/"bad",{key:float("nan")})
        except ValueError:
            assert not (root/"bad").exists()
        else:
            raise AssertionError("nonfinite scenario accepted")
    print("PASS invalid secondary scenarios leave no output directory")
    empty_stats=run(basic,root/"empty",{"tolerance":0,"compare_tolerance":0})
    assert empty_stats["unassigned"]==14
    assert not records(root/"empty/sensitivity-pairs.csv")
    assert all(r["evidence"]=="stable" for r in records(root/"empty/sensitivity-peaks.csv"))
    print("PASS zero-window/no-match dataset keeps 14 stable unassigned rows and empty pair table")

# Both observations may claim one model line. Shifting that line moves its owner.
obs=[(30.,8.),(30.1,6.)]
def contested(x):
    lines=[Line(x,2.9,100,[((1,0,0),2)])]
    assigned,edges=match([p[0] for p in obs],[x],.11)
    return {"reference":(lines,assigned,edges)}
a,b={"tolerance":.11,"offset":0},{"tolerance":.11,"offset":.1}
overview,details=compare(obs,contested(30.),contested(30.1),"owner test",a,b)
assert [d["change"] for d in details]==["reassigned","reassigned"]
assert [d["base_model_owner_id"] for d in details]==[1,1]
assert [d["test_model_owner_id"] for d in details]==[2,2]
assert [d["test_role"] for d in details]==["alternative","assigned"]
print("PASS one reflection changes owner #1 → #2 under +0.10°, with both alternatives retained")
