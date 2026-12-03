#!/usr/bin/env python3
"""Coupon Fold — calibrated development of open constant-width strip sections."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import statistics as st
import sys
import tempfile

from paper import export_packet

FORMAT = "coupon-fold/1"
FIELDS = "id,unit,material,tool,grain,face,t,r,angle,angle_kind,A,B,blank,exclude,review".split(",")
LABELS = ("material", "tool", "grain", "face")
DIMS = ("t", "r", "turn")
EPS = 1e-9


class Invalid(ValueError):
    pass


def number(x, name, positive=False):
    try:
        if isinstance(x, bool):
            raise ValueError
        v = float(x)
        if not math.isfinite(v) or (positive and v <= 0):
            raise ValueError
        return v
    except (TypeError, ValueError):
        raise Invalid(f"{name} 须为{'正' if positive else '有限'}数，收到 {x!r}") from None


def label(x, name):
    if not isinstance(x, str) or not x.strip() or not x.isprintable():
        raise Invalid(f"{name} 须为非空的单行文字")
    return x.strip()


def factor(unit):
    if unit not in ("mm", "in"):
        raise Invalid(f"单位 {unit!r} 无效，使用 mm 或 in")
    return 25.4 if unit == "in" else 1.0


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise Invalid(f"{path} 第 {exc.lineno} 行 JSON 格式有误") from exc


def dump(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def condition(d, scale):
    c = {k: label(d[k], k) for k in LABELS}
    c["t"] = number(d["t"], "t", True) * scale
    c["r"] = number(d["r"], "r", True) * scale
    c["turn"] = number(d["turn"], "turn", True)
    if c["turn"] >= 180:
        raise Invalid("回转角须严格介于 0° 到 180°")
    return c


def same(c, d, tol):
    return all(c[k] == d[k] for k in LABELS) and all(
        abs(c[k] - d[k]) <= tol.get(k, 0) + EPS for k in DIMS)


def setback(c):
    return (c["r"] + c["t"]) * math.tan(math.radians(c["turn"])/2)


def geometry(c, bd):
    a = math.radians(c["turn"])
    ba = 2*setback(c) - bd
    return ba, (ba/a - c["r"])/c["t"]


def normalize(cfg):
    if cfg["schema"] != FORMAT or cfg["source"] not in ("synthetic", "measured"):
        raise Invalid("配置 schema 或 source 无效")
    label(cfg["basis"], "数据来源 basis")
    scale = factor(cfg["unit"])
    groups = {}
    for d in cfg["conditions"]:
        name = label(d["name"], "工况名称")
        c = condition(d, scale)
        tol = {}
        for k, v in d.get("coupon_window", {}).items():
            if k not in DIMS or number(v, k) < 0:
                raise Invalid("coupon_window 仅接受非负 t、r、turn")
            tol[k] = float(v) * (1 if k == "turn" else scale)
        if name in groups or any(same(c,g["condition"],{}) for g in groups.values()):
            raise Invalid(f"工况 {name} 名称或标称条件重复")
        groups[name] = dict(condition=c, window=tol, samples=[])
    if not groups:
        raise Invalid("至少指定一个工况")
    u = {k:number(cfg["u"][k], f"u.{k}") * (1 if k == "turn" else scale)
         for k in ("length","r","t","turn")}
    if min(u.values()) < 0:
        raise Invalid("标准不确定度须非负")
    return groups,u


def coupon_row(row, groups):
    sample = {k:row[k].strip() for k in ("id","exclude","review")}
    label(sample["id"], "试片 id")
    sc = factor(row["unit"])
    angle = number(row["angle"], "angle")
    if row["angle_kind"] not in ("included","turn"):
        raise Invalid("angle_kind 应为 included 或 turn")
    turn = 180-angle if row["angle_kind"] == "included" else angle
    c = condition(dict(row,turn=turn),sc)
    A,B,L = [number(row[k],k,True)*sc for k in ("A","B","blank")]
    bd = A+B-L
    ba,k = geometry(c,bd)
    matched = [name for name,g in groups.items() if same(c,g["condition"],g["window"])]
    if len(matched)>1:
        raise Invalid("同时落入多个试片窗口，请收紧窗口")
    sample.update(c=c,A=A,B=B,blank=L,bd=bd,ba=ba,k=k,flags=[])
    if min(A,B) <= setback(c)+EPS:
        sample["flags"].append("法兰未越过外切点")
    if not -EPS <= k <= 1+EPS:
        sample["flags"].append("K 越出厚度")
    return sample, matched[0] if matched else None


def k_uncertainty(c, bd, u_bd, u):
    # Partial derivatives of K wrt BD, R, t and turn (radians).
    a = math.radians(c["turn"])
    t,r = c["t"],c["r"]
    h = math.tan(a/2)
    derivatives = [-1/(a*t), (2*h/a-1)/t,
                   (bd-r*(2*h-a))/(a*t*t),
                   ((r+t)*(a*(1+h*h)-2*h)+bd)/(a*a*t)]
    return math.hypot(*(d*v for d,v in zip(derivatives,
        [u_bd,u["r"],u["t"],math.radians(u["turn"])])))


def calibrate(cfg, table):
    groups,u = normalize(cfg)
    reader = csv.DictReader(io.StringIO(table))
    if reader.fieldnames != FIELDS:
        raise Invalid("CSV 表头或顺序错误，需要 " + ",".join(FIELDS))
    orphans,ids,issues = [],set(),[]
    for row in reader:
        if None in row or any(x is None for x in row.values()):
            raise Invalid(f"CSV 第 {reader.line_num} 行列数错误")
        try:
            s,name = coupon_row(row,groups)
        except (KeyError,Invalid) as exc:
            raise Invalid(f"CSV 第 {reader.line_num} 行 {exc}") from exc
        if s["id"] in ids:
            raise Invalid(f"试片编号 {s['id']} 重复")
        ids.add(s["id"])
        (groups[name]["samples"] if name else orphans).append(s)
    for name,g in groups.items():
        rows = [s for s in g["samples"] if not s["exclude"]]
        bds = [s["bd"] for s in rows]
        if len(rows) < 3:
            issues.append(f"{name} 至少需要 3 块独立有效试片，现有 {len(rows)}")
        if not rows:
            continue
        med = st.median(bds)
        mad = st.median(abs(v-med) for v in bds)
        for s in rows:
            if s["flags"]:
                issues.append(f"{s['id']} {','.join(s['flags'])}，请复测或填写 exclude 原因")
            if abs(s["bd"]-med)>max(3*1.4826*mad, 3*math.sqrt(3)*u["length"], EPS):
                s["flags"].append("BD 离群")
                if not s["review"]:
                    issues.append(f"{s['id']} BD 离群，复测后填写 review 确认保留或 exclude 原因")
        n = len(rows)
        mean = st.mean(bds)
        sd = st.stdev(bds) if n>1 else 0.0
        uba = math.hypot(sd/math.sqrt(n), math.sqrt(3)*u["length"])
        ba,k = geometry(g["condition"],mean)
        if not -EPS<=k<=1+EPS:
            issues.append(f"{name} 标称工况反算 K 越出厚度，检查试片窗口")
        errors = []
        for s in rows:
            if n>1:
                # Predicted blank of held-out coupon minus its observed blank.
                e = (s["bd"]-mean)*n/(n-1)
                s["loo"] = e
                errors.append(e)
        g.update(n=n,bd=mean,ba=ba,k=k,sd=sd,u_bd=uba,
                 u_k=k_uncertainty(g["condition"],mean,uba,u),
                 loo_rmse=math.sqrt(st.mean(x*x for x in errors)) if errors else None)
    return dict(groups=groups,orphans=orphans,issues=issues,u=u)


def present(data):
    for name,g in data["groups"].items():
        c = g["condition"]
        print(f"\n{name}  {' / '.join(c[k] for k in LABELS)}  t={c['t']:g}  R={c['r']:g} mm  回转 {c['turn']:g}°")
        print(f"试片允许实测偏差 (mm/°) {g['window']}  |  空项为 0")
        print("试片            BD mm     BA mm         K    留一误差 mm   判定")
        for s in g["samples"]:
            state = "剔除 "+s["exclude"] if s["exclude"] else "纳入"
            flags = "、".join(s["flags"])
            loo = f"{s['loo']:+.4f}" if "loo" in s else "—"
            print(f"{s['id']:<12} {s['bd']:8.4f} {s['ba']:9.4f} {s['k']:9.5f} {loo:>11}    {state} {flags} {s['review']}")
        if "bd" in g:
            print(f"均值 BD {g['bd']:.5f} mm   s {g['sd']:.5f} mm   u(BD均值) {g['u_bd']:.5f} mm   K {g['k']:.5f} ± {g['u_k']:.5f} (1u)")
    for s in data["orphans"]:
        print(f"隔离 {s['id']}，工况未匹配 {s['c']}")
    for issue in data["issues"]:
        print("阻断 "+issue)


def develop(data, plan):
    if plan["schema"] != FORMAT:
        raise Invalid("截面 schema 不符")
    sc = factor(plan["unit"])
    title = label(plan["name"],"截面名称")
    width = number(plan["width"],"板带宽度",True)*sc
    dims = [number(x,"外虚交长",True)*sc for x in plan["legs"]]
    faces = {}
    if "inside_faces" in plan:
        mapping = plan["inside_faces"]
        if not isinstance(mapping,dict) or set(mapping)!={"positive","negative"}:
            raise Invalid("inside_faces 应同时指定 positive 与 negative 的物理板面标签")
        faces = {sign:label(f,"inside_faces."+sign) for sign,f in mapping.items()}
        if faces["positive"]==faces["negative"]:
            raise Invalid("正、负弯内面须对应板带的两个不同物理面")
    bends = []
    for i,b in enumerate(plan["bends"],1):
        turn = number(b["turn"],"有符号回转角")
        c = condition(dict(material=plan["material"],grain=plan["grain"],t=plan["t"],
                           tool=b["tool"],face=b["face"],r=b["r"],turn=abs(turn)),sc)
        found = [(name,g) for name,g in data["groups"].items() if same(c,g["condition"],{})]
        if len(found)!=1:
            raise Invalid(f"B{i} 无已锁定的标称工况 {c}，核对单位、面向或另做试片")
        side,other = ("positive","negative") if turn>0 else ("negative","positive")
        face = c["face"]
        if side in faces and face!=faces[side]:
            raise Invalid(f"B{i} 板面冲突：{turn:+g}° 应以 {faces[side]!r} 为弯内面，收到 {face!r}")
        if faces.get(other)==face:
            raise Invalid(f"B{i} 板面冲突：{face!r} 已用于相反折向，请核对两面的物理标记")
        faces[side]=face
        name,g = found[0]
        bends.append(dict(id=f"B{i}",group=name,turn=turn,ba=g["ba"],bd=g["bd"],k=g["k"],
                          setback=setback(c),r=c["r"],direction="UP" if turn>0 else "DOWN"))
    if not bends or len(dims)!=len(bends)+1:
        raise Invalid("N 个折弯需要 N+1 个外虚交长，至少一个折弯")
    used = [0.0] + [b["setback"] for b in bends] + [0.0]
    flats = [d-used[i]-used[i+1] for i,d in enumerate(dims)]
    for i,f in enumerate(flats):
        if f <= EPS:
            raise Invalid(f"L{i+1} 折区相交或相切：外虚交长 {dims[i]:.5f} mm，须大于两侧退距之和 {used[i]+used[i+1]:.5f} mm")
    cursor = 0.0
    for i,b in enumerate(bends):
        start = cursor + flats[i]
        cursor = start + b["ba"]
        b.update(start=start,end=cursor,x=(start+cursor)/2)
    total = cursor + flats[-1]
    counts = {name:sum(b["group"]==name for b in bends) for name in data["groups"]}
    # Same condition reuses a single mean. The instrument term is shared across groups.
    vmean = sum((count*g["sd"])**2/g["n"] for name,g in data["groups"].items()
                if (count:=counts[name]))
    vprocess = sum(counts[name]*g["sd"]**2 for name,g in data["groups"].items())
    umean = math.sqrt(vmean + (len(bends)*math.sqrt(3)*data["u"]["length"])**2)
    return dict(name=title,unit=plan["unit"],width=width,length=total,legs=dims,straights=flats,
                bends=bends,inside_faces=faces,u_mean=umean,u_next=math.hypot(umean,math.sqrt(vprocess)),source_plan=plan)


def fingerprint(body):
    return hashlib.sha256(dump(body).encode()).hexdigest()


def from_lock(path):
    lock = load_json(path)
    body = lock["body"]
    if lock["sha256"] != fingerprint(body):
        raise Invalid("锁定文件校验失败，请从原始配置和 CSV 重新 lock")
    data = calibrate(body["config"],body["csv"])
    if data["issues"]:
        raise Invalid("记录无法锁定："+" / ".join(data["issues"]))
    return lock,data


def firstoff(packet, record):
    """Check a first article against the exact, recalculated released job."""
    lock,data = from_lock(packet/"calibration.lock.json")
    plan = load_json(packet/"plan.json")
    p = develop(data,plan)
    job = fingerprint({"plan":plan,"calibration":lock["sha256"]})
    if record["schema"] != "coupon-fold/firstoff/1" or record["job"] != job:
        raise Invalid("首件记录与该尺寸包的截面或标定版本不符，请核对表头")
    serial = label(record["part_id"],"首件编号")
    if record["source"] not in ("measured","synthetic"):
        raise Invalid("首件 source 须标注 measured 或 synthetic")
    basis=label(record["basis"],"首件测量来源")
    sc=factor(record["unit"])
    m,limits=record["actual"],record["tolerances"]
    if len(m["legs"])!=len(p["legs"]) or len(m["bends"])!=len(p["bends"]):
        raise Invalid("首件实测段数或折数与绑定截面不一致")
    tol={}
    for key in ("leg","blank","t","r","turn"):
        tol[key]=number(limits[key],"公差 "+key)*(1 if key=="turn" else sc)
        if tol[key]<0:
            raise Invalid("公差须为非负半宽")
    print(f"首件 {serial}  |  {record['source']}  |  {basis}")
    print(f"尺寸包 {job[:12]}  |  工况来源 {lock['body']['config']['source']}  |  所有长度 mm")
    flagged=[]
    def check(name,actual,nominal,limit,angular=False):
        delta=actual-nominal
        passed=abs(delta)<=limit+EPS
        unit="°" if angular else "mm"
        print(f"{name:<12} 实测 {actual:10.4f}  目标 {nominal:10.4f}  差 {delta:+10.4f}  ±{limit:g} {unit}  {'范围内' if passed else '超限'}")
        if not passed:
            flagged.append(name)
        return passed
    matched=True
    def same_label(name,actual,expected):
        actual=label(actual,name)
        if actual==expected:
            return True
        print(f"{name} 工况不符，实测 {actual!r} / 锁定 {expected!r}")
        flagged.append(name)
        return False
    for key in ("material","grain"):
        matched=same_label(key,m[key],plan[key]) and matched
    t=number(m["t"],"实测 t",True)*sc
    matched=check("t",t,float(plan["t"])*factor(plan["unit"]),tol["t"]) and matched
    for b,mb in zip(p["bends"],m["bends"]):
        c=data["groups"][b["group"]]["condition"]
        for key in ("tool","face"):
            matched=same_label(b["id"]+" "+key,mb[key],c[key]) and matched
        r=number(mb["r"],b["id"]+" 实测 r",True)*sc
        turn=number(mb["turn"],b["id"]+" 实测回转角")
        if not 0<abs(turn)<180:
            raise Invalid(b["id"]+" 实测回转角应非零且绝对值小于 180°")
        matched=check(b["id"]+" R",r,b["r"],tol["r"]) and matched
        matched=check(b["id"]+" 回转",turn,b["turn"],tol["turn"],True) and matched
        if (turn>0)!=(b["turn"]>0):
            flagged.append(b["id"]+" 折向相反")
            matched=False
    blank=number(m["blank"],"实测原坯",True)*sc
    check("原坯",blank,p["length"],tol["blank"])
    legs=[number(v,"实测外虚交长",True)*sc for v in m["legs"]]
    for i,(act,nom) in enumerate(zip(legs,p["legs"]),1):
        check(f"L{i}",act,nom,tol["leg"])
    observed=sum(legs)-blank
    predicted=sum(b["bd"] for b in p["bends"])
    print(f"整件实测总 BD {observed:.5f} mm")
    if matched:
        print(f"锁定预测总 BD {predicted:.5f} mm；实测减预测 {observed-predicted:+.5f} mm。")
        print("一次整件复核只能观测总扣除；逐折偏差需独立试片或附加测量。")
    else:
        print("工况或折向超出本次检验范围，暂停归因于工况 BD。")
    if flagged:
        print("需复核项目："+"、".join(flagged))
    else:
        print("各项读数落在本次录入的公差内。")
    return 3 if flagged else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    for name in ("inspect","lock"):
        cmd = sub.add_parser(name,help="逐件复核" if name=="inspect" else "冻结已复核工况")
        cmd.add_argument("config")
        cmd.add_argument("csv")
        if name=="lock":
            cmd.add_argument("output")
    cmd = sub.add_parser("reopen",help="从快照重开并复算")
    cmd.add_argument("snapshot")
    cmd = sub.add_parser("unfold",help="展开并生成独立尺寸包")
    cmd.add_argument("snapshot")
    cmd.add_argument("plan")
    cmd.add_argument("output")
    cmd = sub.add_parser("firstoff",help="按尺寸包复核已折首件的外尺寸和实际工况")
    cmd.add_argument("packet",type=Path)
    cmd.add_argument("record")
    args=p.parse_args()
    if args.action=="firstoff":
        return firstoff(args.packet,load_json(args.record))
    if args.action in ("inspect","lock"):
        body=dict(config=load_json(args.config),csv=Path(args.csv).read_text(encoding="utf-8-sig"))
        data=calibrate(body["config"],body["csv"])
        print(f"{body['config']['source']} | {body['config']['basis']}")
        present(data)
        if data["issues"]:
            raise Invalid("修正以上阻断项后重新运行")
        if args.action=="lock":
            path=Path(args.output)
            with tempfile.NamedTemporaryFile(dir=path.parent,mode="w",encoding="utf-8",delete=False) as f:
                tmp=Path(f.name)
                f.write(dump(dict(body=body,sha256=fingerprint(body))))
            try:
                os.link(tmp,path)
            finally:
                tmp.unlink(missing_ok=True)
            print(f"已锁定 {path}   {fingerprint(body)[:12]}")
    else:
        lock,data=from_lock(args.snapshot)
        if args.action=="reopen":
            print(f"{lock['body']['config']['source']}   {lock['sha256']}")
            present(data)
        else:
            part=develop(data,load_json(args.plan))
            job=fingerprint({"plan":part["source_plan"],"calibration":lock["sha256"]})
            export_packet(Path(args.output),part,lock,data,job)
            print(f"{part['name']}   {part['length']:.5f} × {part['width']:.3f} mm   {args.output}")

if __name__=="__main__":
    try:
        sys.exit(main())
    except (Invalid,KeyError,TypeError,AttributeError,OSError,csv.Error,OverflowError,ValueError) as exc:
        print(f"无法完成：{exc}",file=sys.stderr)
        sys.exit(2)
