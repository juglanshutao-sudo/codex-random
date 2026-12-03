"""Offline sand-cone worksheet reconstruction, with row-local diagnostics."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

LB = D(".45359237")
FT3 = D(".028316846592")
MASS = {"kg": D(1), "g": D(".001"), "lb": LB}
VOLUME = {"m3": D(1), "L": D(".001"), "cm3": D(".000001"), "ft3": FT3}
DENSITY = {"kg/m3": D(1), "g/cm3": D(1000), "lb/ft3": LB/FT3}
KEYS = ("cone_id","plate_id","sand_lot")

class Issue(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code

def require(condition, code, detail):
    if not condition:
        raise Issue(code, detail)

def obj(value, name):
    require(isinstance(value,dict),"record_type",name+" 应为对象")
    return value

def seq(value, name):
    require(isinstance(value,list) and len(value)>0,"missing_rows",name+" 需要非空记录列表")
    return value

def label(row,k):
    v = row.get(k)
    require(isinstance(v,str) and bool(v.strip()),"missing_"+k,"缺少 "+k)
    return v

def number(row,k):
    v = row.get(k)
    require(v is not None,"missing_"+k,"缺少 "+k)
    require(isinstance(v,(str,float,int)) and not isinstance(v,bool),"bad_number",k+" 需要数值")
    try:
        n = D(str(v))
        require(n.is_finite() and (n == 0 or abs(n.adjusted()) <= 70),"bad_number",k+" 超出可表示范围")
        return n
    except DecimalException as exc:
        raise Issue("bad_number",k+" 数值无效") from exc

def factor(row,name,table):
    unit = label(row,name)
    require(unit in table,"unit","不支持 "+name+" "+unit)
    return table[unit]

def positive(n, name):
    require(n>0,"nonpositive_"+name,name+" 须大于零")
    return n

def mass(row,k,m):
    n = number(row,k)*m
    require(n>=0,"negative_mass",k+" 质量为负")
    return n

def dropped(row,m):
    obj(row,"称量对")
    delta = mass(row,"before",m)-mass(row,"after",m)
    require(delta>0,"mass_difference","放砂前重须大于余重")
    return delta

def day(row,k):
    s = label(row,k)
    try:
        parsed = date.fromisoformat(s)
        require(parsed.isoformat()==s,"date","日期需 YYYY-MM-DD")
        return parsed
    except ValueError as exc:
        raise Issue("date",k+" 需要 YYYY-MM-DD") from exc

def digest(data):
    canonical = json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()

def formatted(n):
    return format(n.normalize(),"f")

def serialize(record):
    if isinstance(record,D):
        return formatted(record)
    if isinstance(record,dict):
        return {k:serialize(v) for k,v in record.items()}
    if isinstance(record,list):
        return [serialize(v) for v in record]
    return record

def stats(items):
    avg = sum(items)/len(items)
    sd = ((sum((v-avg)**2 for v in items)/(len(items)-1)).sqrt()
          if len(items)>1 else None)
    return {"values":items,"mean":avg,"min":min(items),"max":max(items),
            "sample_sd":sd,"cv_pct":100*sd/avg if sd is not None else None}

def base_report(record):
    return {"id":record.get("id") if isinstance(record,dict) else None,
            "errors":[], "details":[], "notes":[]}

def issue(report,e):
    report["errors"].append(e.code)
    report["details"].append(str(e))

def calibration(raw):
    rep = base_report(raw)
    rep.update(sha256=digest(raw),summary={})
    try:
        row = obj(raw,"校准")
        for k in ("id",*KEYS):
            label(row,k)
        require(day(row,"from")<=day(row,"to"),"date_interval","校准日期区间倒置")
        m = factor(row,"mass_unit",MASS)
        mode = label(row,"mode")
        if mode=="reported":
            label(row,"source")
            rep["notes"].append("reported_calibration")
            correction = positive(mass(row,"cone_plate",m),"cone_plate")
            density = positive(number(row,"sand_density")*factor(row,"density_unit",DENSITY),"sand_density")
        elif mode=="weighed":
            summary = rep["summary"]
            def trials(key):
                return [dropped(r,m) for r in seq(row.get(key),key)]
            summary["cone_plate_kg"] = stats(trials("cone_plate"))
            correction = summary["cone_plate_kg"]["mean"]
            setup = label(row,"vessel_setup")
            require(setup in ("cone_only","cone_plate"),"setup","未知量器安装")
            if setup=="cone_only":
                summary["cone_only_kg"] = stats(trials("cone_only"))
            vessel_c = summary[setup+"_kg"]["mean"]
            v = positive(number(row,"vessel_volume")*factor(row,"volume_unit",VOLUME),"vessel_volume")
            summary["vessel_drop_kg"] = trials("vessel")
            summary["vessel_net_kg"] = [positive(x-vessel_c,"vessel_sand") for x in summary["vessel_drop_kg"]]
            summary["sand_kg_m3"] = stats([x/v for x in summary["vessel_net_kg"]])
            density = summary["sand_kg_m3"]["mean"]
            if any(len(summary[key]["values"])<2 for key in {"cone_plate_kg",setup+"_kg","sand_kg_m3"}):
                rep["notes"].append("single_trial")
        else:
            raise Issue("calibration_mode","标定方式需 weighed 或 reported")
        rep.update(correction_kg=correction,density_kg_m3=density)
    except Issue as e:
        issue(rep,e)
    return rep

def bind(h,rows,cal_reports):
    at = day(h,"date")
    key = tuple(label(h,k) for k in KEYS)
    pin = label(h,"calibration_id") if "calibration_id" in h else None
    if pin:
        picks = [i for i,r in enumerate(cal_reports) if r["id"]==pin]
        require(picks,"calibration_mismatch","固定的校准编号不存在")
        require(len(picks)==1,"ambiguous_calibration","校准编号重复")
        candidates = picks
    else:
        candidates = [i for i,r in enumerate(rows) if isinstance(r,dict) and tuple(r.get(k) for k in KEYS)==key]
    eligible = []
    for i in candidates:
        cal = rows[i]
        if tuple(cal.get(k) for k in KEYS)==key and day(cal,"from")<=at<=day(cal,"to"):
            eligible.append(i)
    require(eligible,"calibration_mismatch","器具、砂批或有效日期不符")
    require(len(eligible)==1,"ambiguous_calibration","存在多个有效版本，请填写 calibration_id")
    rep = cal_reports[eligible[0]]
    require(not rep["errors"],"invalid_calibration","所选校准有错误，见标定报告")
    return rep

def moisture(h):
    row = obj(h.get("moisture"),"含水试验")
    require(label(row,"hole_id")==h["id"],"moisture_mismatch","含水样编号指向其他孔")
    mode = label(row,"mode")
    if mode=="weighed":
        m = factor(row,"mass_unit",MASS)
        tare = mass(row,"tare",m)
        wet = mass(row,"wet_gross",m)
        dry = mass(row,"dry_gross",m)
        require(wet>=dry>tare,"moisture_mass","需 湿总重 ≥ 干总重 > 盒皮")
        q = {"water_kg":wet-dry,"sample_dry_kg":dry-tare}
        return (wet-dry)/(dry-tare),q
    require(mode=="reported","moisture_mode","含水方式需 weighed 或 reported")
    label(row,"source")
    w = number(row,"percent")/100
    basis = label(row,"basis")
    require(w>=0 and basis in ("dry","wet"),"moisture_basis","百分比或基准无效")
    if basis=="wet":
        require(w<1,"moisture_basis","湿基含水率须小于 100%")
        w = w/(1-w)
    return w,{}

def sheet(q):
    def rounded(n,quantum):
        with localcontext() as ctx:
            ctx.prec = max(ctx.prec,n.adjusted()+8)
            return n.quantize(D(quantum),rounding=ROUND_HALF_UP)
    volume = rounded(q["volume_m3"]/FT3,".0001")
    if volume<=0:
        return {"note":"volume_rounds_to_zero"}
    wet = rounded((q["soil_wet_kg"]/LB)/volume,".1")
    w = rounded(q["moisture_dry_pct"],".1")
    dry = rounded(wet/(1+w/100),".1")
    out = {"volume_ft3":str(volume),"moisture_pct":str(w),"wet_pcf":str(wet),"dry_pcf":str(dry)}
    if "reference_kg_m3" in q:
        out["compaction_pct"] = str(rounded(dry*DENSITY["lb/ft3"]*100/q["reference_kg_m3"],"1"))
    return out

def hole(raw,rows,cal_reports,duplicates):
    rep = base_report(raw)
    q = rep["quantities"] = {}
    try:
        h = obj(raw,"测孔")
        ident = label(h,"id")
        require(ident not in duplicates,"duplicate_hole_id","测孔编号重复")
        cal = bind(h,rows,cal_reports)
        rep.update(calibration_id=cal["id"],calibration_sha256=cal["sha256"])
        rep["notes"].extend(cal["notes"])
        conditions = label(h,"conditions")
        require(conditions in ("recorded_suitable","unreported"),"field_conditions","现场报告有方法限制，需复核孔壁、代表性或超粒径处理")
        if conditions=="unreported":
            rep["notes"].append("conditions_unreported")
        m = factor(h,"mass_unit",MASS)
        released = dropped(h.get("sand"),m)
        q.update(sand_released_kg=released,cone_plate_kg=cal["correction_kg"],sand_density_kg_m3=cal["density_kg_m3"])
        net = positive(released-cal["correction_kg"],"hole_sand")
        q["hole_sand_kg"] = net
        if "observed_hole_sand" in h:
            check = obj(h["observed_hole_sand"],"独立净孔砂复核")
            obs = mass(check,"net",m)
            tol = mass(check,"tolerance",m)
            gap = net-obs
            q.update(observed_hole_sand_kg=obs,closure_residual_kg=gap,closure_tolerance_kg=tol)
            require(abs(gap)<=tol,"closure_mismatch","实记净孔砂与放砂差减修正不闭合")
        q["volume_m3"] = net/cal["density_kg_m3"]
        soil = obj(h.get("soil"),"湿土")
        if "net" in soil:
            require("gross" not in soil and "tare" not in soil,"soil_mode","请选净重或总重与皮重")
            wet = mass(soil,"net",m)
        else:
            wet = mass(soil,"gross",m)-mass(soil,"tare",m)
        q["soil_wet_kg"] = positive(wet,"soil")
        q["wet_kg_m3"] = wet/q["volume_m3"]
        w, parts = moisture(h)
        q.update(parts,moisture_dry_pct=100*w,dry_kg_m3=q["wet_kg_m3"]/(1+w))
        if h["moisture"]["mode"]=="reported":
            rep["notes"].append("reported_moisture")
        if "reference" in h:
            ref = obj(h["reference"],"击实对照")
            rid = label(ref,"id")
            require(label(ref,"material")==label(h,"material"),"reference_mismatch","击实对照材料编号不符")
            maximum = positive(number(ref,"density")*factor(ref,"unit",DENSITY),"reference_density")
            q.update(reference_kg_m3=maximum,compaction_pct=100*q["dry_kg_m3"]/maximum)
            rep["reference_id"] = rid
        rep["dot41"] = sheet(q)
    except Issue as e:
        issue(rep,e)
    rep["status"] = "blocked" if rep["errors"] else ("review" if rep["notes"] else "computed")
    return rep

def dispersion(raw, cal):
    """Apply this laboratory's optional CV rule to the repeated sand densities."""
    limit = number(raw,"sand_cv_limit_pct") if "sand_cv_limit_pct" in raw else None
    require(limit is None or limit>=0,"bad_cv_limit","砂密度 CV 限值须为非负百分数")
    cv = cal["summary"].get("sand_kg_m3",{}).get("cv_pct")
    if cv is None:
        decision = "unavailable"
    elif limit is None:
        decision = "no_limit"
    else:
        decision = "exceeded" if cv>limit else "within"
    if decision in ("no_limit","exceeded"):
        cal["notes"].append("sand_cv_"+decision)
    return {"cv_pct":cv,"limit_pct":limit,"decision":decision}


def omitted_calibrations(raw,cal):
    """Recompute both installation corrections following one removed weighing."""
    if raw["mode"]=="reported":
        return [],[]
    s = cal["summary"]
    setup = raw["vessel_setup"]
    volume = number(raw,"vessel_volume")*factor(raw,"volume_unit",VOLUME)
    groups = {"cone_plate":s["cone_plate_kg"]["values"],"vessel":s["vessel_drop_kg"]}
    if setup=="cone_only":
        groups["cone_only"] = s["cone_only_kg"]["values"]
    vessel_drops = groups["vessel"]
    min_drop = min(vessel_drops)
    mean_drop = sum(vessel_drops)/len(vessel_drops)
    cone_on_vessel = s[setup+"_kg"]["mean"]
    trials, singletons = [],[]
    for group,values in groups.items():
        if len(values)==1:
            singletons.append(group)
            continue
        total = sum(values)
        for i,value in enumerate(values,1):
            remaining = (total-value)/(len(values)-1)
            field_c = remaining if group=="cone_plate" else cal["correction_kg"]
            vessel_c = remaining if group==setup else cone_on_vessel
            drop = remaining if group=="vessel" else mean_drop
            scenario = {"source":f"{group}[{i}]","correction_kg":field_c}
            # When only a vessel observation is removed the remaining original
            # net pours are already validated. A changed cone correction must
            # keep every unchanged vessel pour positive.
            if group==setup and min_drop<=vessel_c:
                scenario["error"] = "nonpositive_vessel_sand"
            else:
                scenario["sand_density_kg_m3"] = (drop-vessel_c)/volume
            trials.append(scenario)
    return trials,singletons


IMPACT_STEP = D("1e-12")  # kg/m³, fixed in SI across input unit systems


def rounded_impact(delta):
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec,delta.adjusted()-IMPACT_STEP.as_tuple().exponent+2)
        return delta.quantize(IMPACT_STEP,rounding=ROUND_HALF_UP) + D(0)


def hole_influence(q,scenarios,singletons,archive_version):
    baseline = q["dry_kg_m3"]
    dry_soil = q["soil_wet_kg"]/(1+q["moisture_dry_pct"]/100)
    results = []
    for s in scenarios:
        result = {"source":s["source"]}
        results.append(result)
        if "error" in s:
            result["error"] = s["error"]
            continue
        net = q["sand_released_kg"]-s["correction_kg"]
        if net<=0:
            result["error"] = "nonpositive_hole_sand"
            continue
        dry = (s["sand_density_kg_m3"]/net)*dry_soil
        delta = dry-baseline
        if archive_version>=3:
            delta = rounded_impact(delta)
        result.update(dry_kg_m3=dry,delta_kg_m3=delta)
        if "observed_hole_sand_kg" in q:
            gap = net-q["observed_hole_sand_kg"]
            result["closure_residual_kg"] = gap
            result["closure_within_tolerance"] = abs(gap)<=q["closure_tolerance_kg"]
    valid = [r for r in results if "delta_kg_m3" in r]
    biggest = max((abs(r["delta_kg_m3"]) for r in valid),default=None)
    state = "complete" if len(valid)==len(results) and not singletons else "partial"
    if not results:
        state = "no_repeats"
    return {"state":state,"baseline_dry_kg_m3":baseline,"singleton_groups":singletons,
            "trials":results,"max_abs_delta_kg_m3":biggest,
            "max_sources":[r["source"] for r in valid if abs(r["delta_kg_m3"])==biggest]}


def add_calibration_review(raw,cal):
    if cal["errors"]:
        return
    try:
        cal["dispersion"] = dispersion(raw,cal)
        cal["omissions"],cal["singleton_groups"] = omitted_calibrations(raw,cal)
    except Issue as exc:
        issue(cal,exc)


def add_hole_review(h,cal_by_sha,archive_version):
    cal = cal_by_sha.get(h.get("calibration_sha256"))
    if cal is not None:
        h["dispersion"] = cal["dispersion"]
    if "dry_kg_m3" not in h["quantities"]:
        h["influence"] = {"state":"dry_density_unavailable"}
    elif "reported_calibration" in cal["notes"]:
        h["influence"] = {"state":"reported_only"}
    else:
        h["influence"] = hole_influence(h["quantities"],cal["omissions"],cal["singleton_groups"],archive_version)


def audit(data, *, archive_version=3):
    obj(data,"批次")
    require(data.get("schema")=="sandcone/1","schema","需要 sandcone/1 批次")
    raw = seq(data.get("calibrations"),"calibrations")
    holes = seq(data.get("holes"),"holes")
    cals = [calibration(r) for r in raw]
    count = Counter(r["id"] for r in cals if isinstance(r["id"],str))
    for r in cals:
        if isinstance(r["id"],str) and count[r["id"]]>1:
            issue(r,Issue("duplicate_calibration_id","校准编号重复"))
    if archive_version>=2:
        for row,cal in zip(raw,cals):
            add_calibration_review(row,cal)
    counts = Counter(r["id"] for r in holes if isinstance(r,dict) and isinstance(r.get("id"),str))
    duplicates = {k for k,v in counts.items() if v>1}
    reports = [hole(h,raw,cals,duplicates) for h in holes]
    if archive_version>=2:
        by_sha = {c["sha256"]:c for c in cals if not c["errors"]}
        for h in reports:
            add_hole_review(h,by_sha,archive_version)
    return serialize({"calibrations":cals,"holes":reports})

def read(path):
    def no_duplicates(pairs):
        out = {}
        for key,value in pairs:
            require(key not in out,"duplicate_field","JSON 字段重复 "+key)
            out[key] = value
        return out
    def bad_constant(value):
        raise Issue("bad_number","JSON 中出现 "+value)
    return json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=no_duplicates,parse_constant=bad_constant)

def write_archive(path,data,report):
    packed = {"schema":"sandcone-archive/3","input_sha256":digest(data),"input":data,"report":report}
    blank = None
    try:
        with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,encoding="utf-8",delete=False) as f:
            blank = Path(f.name)
            json.dump(packed,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
        os.replace(blank,path)
    finally:
        if blank is not None:
            blank.unlink(missing_ok=True)

def render(rep):
    for c in rep["calibrations"]:
        print(f"标定 {c['id']}  {c['sha256'][:12]}")
        if c["errors"]:
            print("  需复核", " / ".join(c["details"]))
        else:
            print(f"  锥及底板 {c['correction_kg']} kg，标定砂 {float(c['density_kg_m3']):.5f} kg/m³")
            for key,stats_ in c["summary"].items():
                if isinstance(stats_,dict):
                    cv = stats_["cv_pct"]
                    print(f"  {key} ×{len(stats_['values'])}，变异系数 "+(f"{float(cv):.4f}%" if cv is not None else "缺重复"))
    for h in rep["holes"]:
        print(f"孔 {h['id']}  {h['status']}  标定 {h.get('calibration_id','—')}")
        q = h["quantities"]
        if "hole_sand_kg" in q:
            print(f"  放砂 {float(q['sand_released_kg']):.6g} − 锥板 {float(q['cone_plate_kg']):.6g} = 孔砂 {float(q['hole_sand_kg']):.6g} kg")
        if "closure_residual_kg" in q:
            print(f"  独立孔砂差 {q['closure_residual_kg']} kg，允许 {q['closure_tolerance_kg']} kg")
        for key,title,unit in [("volume_m3","孔积","m³"),("wet_kg_m3","湿密度","kg/m³"),
                               ("moisture_dry_pct","干基含水率","%"),("dry_kg_m3","干密度","kg/m³"),
                               ("compaction_pct","压实度","%")]:
            if key in q:
                print(f"  {title} {float(q[key]):.8g} {unit}")
        if "dot41" in h:
            print("  DOT-41", "  ".join(k+"="+v for k,v in h["dot41"].items()))
        if "dispersion" in h:
            rule = h["dispersion"]
            cv = rule["cv_pct"]
            limit = rule["limit_pct"]
            labels = {"no_limit":"未填实验室限值，待判","exceeded":"超过实验室限值，请复核",
                      "within":"在实验室限值内","unavailable":"缺重复原始称量，无法判定"}
            print("  标定砂密度 CV", (cv+"%" if cv is not None else "—"),
                  "实验室限值", (limit+"%" if limit is not None else "—"),labels[rule["decision"]])
        if "influence" in h:
            inf = h["influence"]
            states = {"no_repeats":"各组仅一次称量","reported_only":"仅有发布标定值",
                      "dry_density_unavailable":"缺基准干密度","partial":"部分剔除可算","complete":"全部剔除可算"}
            print("  留一复算",states[inf["state"]])
            if inf.get("max_abs_delta_kg_m3") is not None:
                print("  最大干密度绝对变化",f"{float(inf['max_abs_delta_kg_m3']):.8g} kg/m³",
                      "来源", "、".join(inf["max_sources"]))
        if h["notes"]:
            print("  证据限制", ", ".join(h["notes"]))
        for code,detail in zip(h["errors"],h["details"]):
            print("  复核项",code,detail)

def main(argv=None):
    parser = argparse.ArgumentParser(description="砂锥现场测点逐孔复算与归档")
    sub = parser.add_subparsers(dest="cmd",required=True)
    run = sub.add_parser("audit",help="计算输入批次")
    run.add_argument("input",type=Path)
    run.add_argument("-o","--output",type=Path,help="写入可重开 JSON 档案")
    reopen = sub.add_parser("reopen",help="从档案输入重新计算并与存档逐栏对比")
    reopen.add_argument("input",type=Path)
    args = parser.parse_args(argv)
    try:
        data = read(args.input)
        if args.cmd=="audit":
            rep = audit(data)
            if args.output:
                require(args.output.resolve()!=args.input.resolve(),"path_collision","档案路径与输入重合")
                write_archive(args.output,data,rep)
        else:
            obj(data,"档案")
            version = {"sandcone-archive/1":1,"sandcone-archive/2":2,"sandcone-archive/3":3}.get(str(data.get("schema")))
            require(version is not None,"archive_schema","无法识别归档格式")
            require("input" in data and data.get("input_sha256")==digest(data["input"]),"input_changed","归档输入摘要不符")
            rep = audit(data["input"],archive_version=version)
            require(data.get("report")==rep,"report_changed","归档报告与复算不同")
            print(f"归档 v{version} 回读一致",data["input_sha256"])
        render(rep)
        return int(any(h["status"]=="blocked" for h in rep["holes"]) or any(c["errors"] for c in rep["calibrations"]))
    except (ValueError,DecimalException,OSError) as exc:
        print("无法完成",str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
