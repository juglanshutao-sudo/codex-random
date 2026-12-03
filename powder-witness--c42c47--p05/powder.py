"""粉晶对峰台 — compare known crystal structures to picked powder peaks."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from core import match, number, pattern


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"two_theta","intensity"} <= set(reader.fieldnames or []):
            raise ValueError("CSV 必须有 two_theta,intensity 列")
        rows = []
        for i, row in enumerate(reader,2):
            x = number(row["two_theta"], f"CSV 行 {i} 角度")
            intensity = number(row["intensity"], f"CSV 行 {i} 强度")
            if not 0 < x < 180 or intensity < 0:
                raise ValueError(f"CSV 行 {i} 需要 0 < 2θ < 180 和非负强度")
            rows.append((x,intensity))
    return sorted(rows)


def snapshot(base, config, out):
    dest=out/"inputs"
    dest.mkdir()
    expected=config.pop("sha256",{})
    hashes={}
    def copy_input(src,name):
        source=base/src
        data=source.read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        if src in expected and digest != expected[src]:
            raise ValueError(f"复开校验失败 {src}")
        (dest/name).write_bytes(data)
        key=f"inputs/{name}"
        hashes[key]=digest
        return key
    config["peaks"]=copy_input(config["peaks"],"observed.csv")
    for i,c in enumerate(config["candidates"],1):
        c["cif"]=copy_input(c["cif"],f"phase-{i}.cif")
    config["sha256"]=hashes
    (out/"session.json").write_text(json.dumps(config,ensure_ascii=False,indent=2)+"\n")


def validate(cfg):
    for field in ("wavelength","offset","tolerance","min_relative"):
        cfg[field]=number(cfg[field],field)
    low,high=(number(x,"range") for x in cfg["range"])
    cfg["range"]=[low,high]
    if not (0<low<high<180 and cfg["wavelength"]>0 and 0<=cfg["tolerance"]<180 and 0<=cfg["min_relative"]<=100):
        raise ValueError("检查角域 (0,180)、正波长、非负容差和 0–100 强度门槛")
    if not isinstance(cfg["candidates"],list) or not cfg["candidates"]:
        raise ValueError("需要至少一个候选 CIF")
    names=[c["name"] for c in cfg["candidates"]]
    if len(set(names))!=len(names) or any(not isinstance(n,str) or not n.strip() for n in names):
        raise ValueError("候选名称须非空且唯一")
    if not isinstance(cfg["title"],str) or not cfg["title"].strip():
        raise ValueError("请填写样品名称 title")


def calculate(cfg, out, obs):
    result = {}
    low,high = cfg["range"]
    angles = [p[0] for p in obs]
    for candidate in cfg["candidates"]:
        lines = pattern(out/candidate["cif"], cfg["wavelength"], low, high,
                        cfg["min_relative"], cfg["offset"])
        assignments, edges = match(angles, [p.angle for p in lines], cfg["tolerance"])
        result[candidate["name"]] = (lines, assignments, edges)
    return result


def run(session, output, overrides):
    cfg=json.loads(session.read_text(encoding="utf-8"))
    cfg.update({key:v for key,v in overrides.items() if v is not None})
    validate(cfg)
    output=output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise ValueError(f"输出目录已存在，选择新目录 {output}")
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".powder-") as tmp:
        out=Path(tmp)/"bundle"
        out.mkdir()
        snapshot(session.parent,cfg,out)
        low,high=cfg["range"]
        peaks=read_csv(out/cfg["peaks"])
        obs=[p for p in peaks if low<=p[0]<=high]
        outside=[p for p in peaks if not low<=p[0]<=high]
        if not obs:
            raise ValueError("角域内没有实测峰")
        result=calculate(cfg,out,obs)
        from report import write_results
        stats=write_results(out,cfg,obs,result,outside)
        scenarios = []
        for key,label in (("tolerance","容差对照"),("offset","零偏对照")):
            option = "compare_"+key
            if option in cfg:
                other = dict(cfg, **{key:cfg[option]})
                validate(other)
                scenarios.append((other,calculate(other,out,obs),label))
        if scenarios:
            from sensitivity import export
            export(out,obs,cfg,result,scenarios)
        # Claim a fresh target atomically. A competing export can never replace it.
        output.mkdir()
        try:
            for child in out.iterdir():
                child.rename(output/child.name)
        except BaseException:
            shutil.rmtree(output)
            raise
    return stats


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session",type=Path,help="输入 JSON 或结果包中的 session.json")
    parser.add_argument("output",type=Path,help="新输出目录")
    for key in ("wavelength","offset","tolerance","min-relative","compare-tolerance","compare-offset"):
        parser.add_argument("--"+key,type=float)
    parser.add_argument("--range",nargs=2,type=float)
    args=parser.parse_args()
    try:
        stats=run(args.session,args.output,{k:v for k,v in vars(args).items() if k not in ("session","output")})
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
        parser.exit(2,f"输入或导出失败：{exc}\n")
    for p in stats["phases"]:
        rms = f'{p["rms_deg"]:.6f}°' if p["rms_deg"] is not None else "—"
        print(f'{p["phase"]:<16} {p["matches"]}/{p["observed"]} matched · {p["missing_reflections"]} missing model lines · RMS {rms}')
    print(f'{stats["ambiguous"]} shared · {stats["unassigned"]} outside all candidates · {stats["outside"]} outside scan window')
    print(args.output/"overlay.png")
    if (args.output/"sensitivity.md").is_file():
        print(args.output/"sensitivity.md")


if __name__=="__main__":
    main()
