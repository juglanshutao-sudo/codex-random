"""Validate an editable score and prepare an auditable classroom kit plan."""
import math
import re
from datetime import date
from engine import fill_bounds, pack, predicted

MODEL = {"round": "loose", "marquise": "loose", "teardrop": "loose",
         "scroll": "open", "tight": "tight"}
FAMILY = {"round": "松圆", "marquise": "眼形", "teardrop": "水滴", "scroll": "开口卷", "tight": "紧圆"}
ORIGIN = {"simulated": "模拟量测", "measured": "用户实测记录", "assumed": "假设区间"}
STATUS = {"packed": "可按上界备料", "impossible": "上界排料不可行", "undecided": "搜索未决"}


class InputError(ValueError):
    pass


def check(condition, where, message):
    if not condition:
        raise InputError(f"{where} — {message}")


def number(value, label, lo, hi, integer=False):
    check(type(value) in ((int,) if integer else (int, float)) and lo <= value <= hi,
          label, f"请输入 {lo} 至 {hi} 之间的{'整数' if integer else '有限数'}")
    return value


def pair(value, label, lo, hi):
    check(isinstance(value, list) and len(value) == 2, label, "需要 [下界, 上界]")
    for n in value:
        number(n, label, lo, hi)
    check(value[0] <= value[1], label, "区间下界超过上界")
    return value


def string(value, label, maximum=60):
    check(isinstance(value, str) and 0 < len(value.strip()) <= maximum and all(c.isprintable() for c in value),
          label, f"请输入 1 至 {maximum} 个可打印字符")
    return value


def ident(value, label):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,11}", value),
          label, "编号须以英文字母开头，最多 12 个字母、数字、下划线或连字符")
    return value


def fields(obj, names, where):
    check(isinstance(obj, dict), where, "需要对象")
    for key in names.split():
        check(key in obj, where, "缺少字段 " + key)


def sequence(seq, where, lo, hi):
    check(isinstance(seq,list) and lo <= len(seq) <= hi, where, f"列表长度应为 {lo}–{hi}")
    return seq


def provenance(obj, where, allowed):
    fields(obj, "origin source date", where)
    check(obj["origin"] in allowed, where, "来源类别不适用")
    string(obj["source"],where + ".source",100)
    try:
        date.fromisoformat(obj["date"])
    except (TypeError, ValueError):
        raise InputError(where + ".date — 需要 ISO 日期 YYYY-MM-DD") from None


def compile_score(s, limit=100000):
    fields(s, "schema title kits kerf_mm trim_each_mm reusable_mm batches stocks parts stems", "score")
    check(s["schema"] == "curl-allowance/1", "schema", "版本未支持")
    string(s["title"], "title", 36)
    kits = number(s["kits"],"kits",1,100,True)
    kerf = number(s["kerf_mm"],"kerf_mm",0,20,True)
    trim = number(s["trim_each_mm"],"trim_each_mm",0,100,True)
    reuse = number(s["reusable_mm"],"reusable_mm",1,10000,True)
    batches, models = {}, {}
    for b in sequence(s["batches"],"batches",1,24):
        fields(b, "id name color width_mm thickness core_mm measurement calibration", "batches")
        k = ident(b["id"],"batch.id")
        check(k not in batches,k,"纸批编号重复")
        batches[k] = b
        provenance(b["measurement"],k+".measurement",("simulated","measured"))
        string(b["name"],k + ".name",16)
        check(isinstance(b["color"],str) and re.fullmatch(r"#[0-9a-fA-F]{6}",b["color"]),k,"颜色须为 #RRGGBB")
        number(b["width_mm"],k+".width_mm",.1,30)
        t = pair(b["thickness"],k+".thickness",.01,3)
        core = number(b["core_mm"],k+".core_mm",.1,20)
        fields(b["calibration"],"",k+".calibration")
        for group,c in b["calibration"].items():
            where = k+"."+group
            check(group in ("loose","open"),where,"标定分组须为 loose 或 open")
            fields(c, "samples", where)
            sequence(c["samples"],where+".samples",0,100)
            provenance(c,where,("simulated","measured") if c["samples"] else ("assumed",))
            if c["samples"]:
                for j,a in enumerate(c["samples"],1):
                    w = f"{where}.samples[{j}]"
                    fields(a,"release length",w)
                    pair(a["release"],w+".release",core+1e-6,100)
                    pair(a["length"],w+".length",.1,20000)
                fill = fill_bounds(c["samples"],t,core)
                check(fill[1] <= 1.000001,where,"样本计算的最高填充率超过 1，请核对纸厚、长度、芯径与释放直径")
                span = [min(a["release"][0] for a in c["samples"]),max(a["release"][1] for a in c["samples"])]
            else:
                fields(c,"assumed_fill",where)
                fill = pair(c["assumed_fill"],where+".assumed_fill",.001,1)
                span = None
            models[k,group] = dict(fill=fill, release_span=span, samples=len(c["samples"]),
                                    **{v:c[v] for v in ("origin","source","date")})
    for path in sequence(s["stems"],"stems",0,60):
        sequence(path,"stem",8,8)
        for i,n in enumerate(path):
            number(n,"stem x/y",0,176 if i%2==0 else 160)
    parts, units, used_ids = [], {}, set()
    for p in sequence(s["parts"],"parts",1,120):
        fields(p,"id batch shape release glue_mm x y w h angle label_dx label_dy","parts")
        k = ident(p["id"],"part.id")
        check(k not in used_ids,k,"部件编号重复")
        used_ids.add(k)
        b = p["batch"]
        check(isinstance(b,str) and b in batches,k,"纸批不存在")
        shape = p["shape"]
        check(isinstance(shape,str) and shape in MODEL,k,"卷形不支持")
        batch = batches[b]
        diameter = pair(p["release"],k+".release",batch["core_mm"]+1e-6,100)
        glue = number(p["glue_mm"],k+".glue_mm",0,30)
        number(p["angle"],k+".angle",-360,360)
        for field in ("w","h"):
            number(p[field],k+"."+field,1,60)
        number(p["x"],k+".x",0,176)
        number(p["y"],k+".y",0,160)
        angle = math.radians(p["angle"])
        for pos,a,bcoef,bound in (("x",math.cos(angle),math.sin(angle),176),
                                   ("y",math.sin(angle),math.cos(angle),160)):
            half_extent = (abs(a)*p["w"] + abs(bcoef)*p["h"])/2
            check(half_extent <= p[pos] <= bound-half_extent,k,"旋转后的定位轮廓超出画框")
        for field,pos,bound in (("label_dx","x",176),("label_dy","y",160)):
            off = number(p[field],k+"."+field,-40,40)
            check(2<=p[pos]+off<=bound-2,k,"部件标号锚点超出画框")
        group = MODEL[shape]
        m = {"fill": [1,1], "origin":"ideal", "release_span":None} if group=="tight" else models.get((p["batch"],group))
        check(m is not None,k,f"缺少纸批 {p['batch']} 的 {group} 标定；无样本时请显式提供假设区间")
        low,high = predicted(m["fill"],diameter,batch["thickness"],batch["core_mm"])
        upper = math.ceil(high + glue)
        span = m["release_span"]
        out = bool(span and (diameter[0] < span[0] or diameter[1] > span[1]))
        row = dict(id=k,batch=p["batch"],shape=shape,group=group,origin=m["origin"],extrapolated=out,
                   length_low_mm=low+glue,length_high_mm=high+glue,cut_mm=upper,
                   kerf_mm=kerf, consumed_mm=upper+kerf)
        parts.append(row)
        for i in range(1,kits+1):
            units[f"{i:02d}.{k}"] = row
    check(len(units)<=240,"kits × parts","一次最多 240 个单件；请按实际原料分批建档")
    stock_rows = {}
    for st in sequence(s["stocks"],"stocks",0,200):
        fields(st,"id batch length_mm","stocks")
        k = ident(st["id"],"stock.id")
        check(k not in stock_rows,k,"原料条编号重复")
        check(isinstance(st["batch"],str) and st["batch"] in batches,k,"原料纸批不存在")
        number(st["length_mm"],k+".length_mm",max(1,2*trim),100000,True)
        stock_rows[k] = st
    groups = {}
    for k in batches:
        need=[(uid,p["consumed_mm"]) for uid,p in units.items() if p["batch"]==k]
        stock=[(i,p["length_mm"]-2*trim) for i,p in stock_rows.items() if p["batch"]==k]
        result = pack(need,stock,limit)
        if result["status"]=="packed":
            for row in result["stocks"]:
                pos=trim
                cuts=[]
                for uid in row["units"]:
                    stop = pos+units[uid]["cut_mm"]
                    cuts.append(dict(unit=uid,start_mm=pos,end_mm=stop,kerf_end_mm=stop+kerf))
                    pos=stop+kerf
                row.update(cuts=cuts,length_mm=stock_rows[row["id"]]["length_mm"],
                           offcut_kind=("unopened" if not cuts else "none" if row["remaining"]==0 else
                                        "reusable" if row["remaining"]>=reuse else "scrap"))
                if not cuts:
                    row["remaining"] = row["length_mm"]
        groups[k]=result
    status = ("impossible" if any(g["status"]=="impossible" for g in groups.values())
              else "undecided" if any(g["status"]=="undecided" for g in groups.values()) else "packed")
    return dict(schema="curl-plan/1", title=s["title"], kits=kits,status=status,
                calibrations={k:{g:m for (i,g),m in models.items() if i==k} for k in batches},
                parts=parts, groups=groups)
