"""Batch document, physical calculations and review decisions for Strip Break."""
import csv
import hashlib
import json
import math
import os
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path

LENGTH = {"mm": 1.0, "um": 0.001, "m": 1000.0}
FORCE = {"N": 1.0, "mN": 0.001, "kN": 1000.0}
META = ("id","direction","method","x_unit","y_unit","width_mm","span_mm","thickness_mm",
        "grammage_g_m2","speed_mm_min","temp_c","rh_pct","observation")
COHORT = ("method","x_mode","span_mm","width_mm","thickness_mm","grammage_g_m2","speed_mm_min","temp_c","rh_pct","direction")
METRICS = ("strength_kN_m","peak_strain_pct","tea_J_m2","break_strain_pct")
RESULTS = ("id","direction","method","status","reason","start_sample","search_end","peak_sample","break_sample",
           "peak_load","load_unit","start_load","tail_samples","work_J",*METRICS,
           "tensile_index_Nm_g","tea_index_J_g","calculation","diagnostic","observation","review_note")

class Invalid(ValueError):
    pass

def number(value, label):
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise Invalid(f"{label} 应为实数，收到 {value!r}") from None
    if not math.isfinite(result):
        raise Invalid(f"{label} 须为有限数")
    return result

def csv_rows(path, required):
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        table = csv.DictReader(stream)
        fields = table.fieldnames or []
        if len(set(fields)) != len(fields) or set(fields) != set(required):
            raise Invalid(f"{path.name} 列名应为 {','.join(required)}")
        for row in table:
            if None in row or None in row.values():
                raise Invalid(f"{path.name} 第 {table.line_num} 行列数不符")
            yield table.line_num, {k:v.strip() for k,v in row.items()}

def read_input(folder, title):
    if not title.strip():
        raise Invalid("批次名称不能为空")
    members = {}
    for line, m in csv_rows(folder/'specimens.csv', META):
        ident = m['id']
        if not ident or ident in members or m['direction'] not in ("MD","CD") or not m['method']:
            raise Invalid(f"specimens.csv 第 {line} 行试条编号、方向或方法不合法")
        for key in META[5:-1]:
            m[key] = number(m[key], f"{ident} {key}") if m[key] else None
            if m[key] is not None:
                if key == "rh_pct" and not 0 <= m[key] <= 100:
                    raise Invalid(f"{ident} 湿度超出 0–100%")
                if key not in ("temp_c","rh_pct") and m[key] <= 0:
                    raise Invalid(f"{ident} {key} 必须为正")
        if m['x_unit'] in LENGTH and m['y_unit'] in FORCE and m['width_mm'] and m['span_mm']:
            m['x_mode'] = "force-extension"
        elif (m['x_unit'],m['y_unit']) == ('%','MPa') and m['thickness_mm']:
            m['x_mode'] = "stress-strain"
        else:
            raise Invalid(f"{ident} 力–伸长需有效单位、宽度及夹距；曲线读数需 %、MPa 及厚度")
        m.update(points=[],review={"status":"pending","start":1,"stop":None,"fracture":None,"reason":"","note":""})
        members[ident] = m
    if not members:
        raise Invalid("试条清单为空")
    for line, row in csv_rows(folder/'curves.csv', ('id','extension','load')):
        if row['id'] not in members:
            raise Invalid(f"curves.csv 第 {line} 行编号 {row['id']!r} 未登记")
        point = [number(row[k],f"curves.csv 第 {line} 行 {k}") for k in ("extension","load")]
        members[row['id']]['points'].append(point)
    for member in members.values():
        result(member)
    source = folder/'source.txt'
    return {"format":"strip-break/1","batch":title,"members":members,"history":[],
            "source":source.read_text(encoding="utf-8").strip() if source.exists() else "",
            "input_sha256":{name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ("specimens.csv","curves.csv")}}

def result(m):
    p, rev = m['points'],m['review']
    start, end = rev['start']-1, rev['fracture']
    stop = rev.get('stop') or len(p)
    unit = "N" if m['x_mode']=="force-extension" else "MPa"
    length_factor = (100*LENGTH[m['x_unit']]/m['span_mm']
                     if m['x_mode']=="force-extension" else 1.0)
    if start < 0 or (start and start >= len(p)-1):
        raise Invalid(f"{m['id']} 起算点后须有至少一个样点（总数 {len(p)}）")
    if rev.get('stop') is not None and not start+1 < stop <= len(p):
        raise Invalid(f"{m['id']} 峰值搜索终点须在起算点之后、曲线范围之内")
    if end is not None and not start+1 <= end <= len(p):
        raise Invalid(f"{m['id']} 断裂记录须在起算点和末个原始样点之间")
    base = dict.fromkeys(RESULTS)
    base.update(id=m['id'],direction=m['direction'],method=m['method'],status=rev['status'],
                reason=rev['reason'],observation=m['observation'],review_note=rev['note'],
                calculation="unavailable",load_unit=unit,start_sample=start+1 if p else None,
                search_end=stop,break_sample=end)
    if p:
        base['start_load']=p[start][1]*FORCE.get(m['y_unit'],1)
        if end:
            base['break_strain_pct']=(p[end-1][0]-p[start][0])*length_factor
    if stop <= start+1:
        return base | {"diagnostic":f"仅有 {len(p)} 个样点，缺少完整加载段"}
    peak = max(range(start,stop), key=lambda i:p[i][1])
    if peak == start or p[peak][1] <= 0 or p[peak][0] <= p[start][0]:
        return base | {"diagnostic":"所选区间载荷全零" if all(y==0 for _,y in p[start:stop])
                       else "起算后缺少位移增加且载荷为正的峰值"}
    dx = [p[i+1][0]-p[i][0] for i in range(start, peak)]
    reversal = next((i for i,delta in enumerate(dx,start+2) if delta < 0),None)
    if reversal is not None:
        return base | {"diagnostic":f"样点 {reversal} 位移回退，随后出现更高读数。核对首次加载是否在样点 {reversal-1} 结束，可用 --end-search 重新选窗"}
    area = math.fsum(step*(p[i][1]+p[i+1][1])/2 for i,step in enumerate(dx,start))
    displacement = p[peak][0] - p[start][0]
    if end is not None and end < peak+1:
        raise Invalid(f"{m['id']} 断裂记录须在峰值样点 {peak+1} 至 {len(p)} 内")
    if m['x_mode'] == "force-extension":
        xf, yf = LENGTH[m['x_unit']], FORCE[m['y_unit']]
        scale = xf * 100 / m['span_mm']
        strength = p[peak][1] * yf / m['width_mm']
        work = area * xf * yf / 1000
        tea = work * 1e6 / (m['span_mm']*m['width_mm'])
        peak_load, start_load, unit = p[peak][1]*yf, p[start][1]*yf, "N"
    else:
        scale, work, unit = 1.0, None, "MPa"
        peak_load,start_load = p[peak][1],p[start][1]
        strength = peak_load*m['thickness_mm']
        tea = area * m['thickness_mm'] * 10
    grammage = m['grammage_g_m2']
    flags=[]
    if stop<len(p):
        flags.append(f"窗口外保留 {len(p)-stop} 点，最高读数 {max(y for _,y in p[stop:]):.5g} {m['y_unit']}")
    if peak+1==stop:
        flags.append("峰值位于搜索末点，需核对采集边界")
    if peak+1 < stop and p[peak+1][1] == p[peak][1]:
        flags.append("曲线有峰值平台，采用首次峰点")
    return base | dict(calculation="available",diagnostic="；".join(flags),
        start_sample=start+1,search_end=stop,peak_sample=peak+1,break_sample=end,peak_load=peak_load,load_unit=unit,
        start_load=start_load,tail_samples=len(p)-peak-1,work_J=work,strength_kN_m=strength,
        peak_strain_pct=displacement*scale,tea_J_m2=tea,break_strain_pct=(p[end-1][0]-p[start][0])*scale if end else None,
        tensile_index_Nm_g=strength*1000/grammage if grammage else None,tea_index_J_g=tea/grammage if grammage else None,
        observation=m['observation'],review_note=rev['note'])

def revise(doc, ident, status, start, fracture, reason, note, stop=None):
    if ident not in doc['members']:
        raise Invalid("找不到试条 "+ident)
    m=doc['members'][ident]
    old=m['review'].copy()
    if status == 'reject' and not reason.strip():
        raise Invalid("剔除时须填写观察依据 --reason")
    if not note.strip():
        raise Invalid("请输入复核依据 --note")
    new={"status":status,"start":start if start is not None else old['start'],
         "stop":old.get("stop") if stop is None else stop or None,
         "fracture":old['fracture'] if fracture is None else fracture or None,
         "reason":reason.strip(),"note":note.strip()}
    candidate = m | {"review":new}
    evaluated = result(candidate)
    if status == 'accept' and evaluated['calculation']!='available':
        raise Invalid(f"{ident} 缺少可计算加载段：{evaluated['diagnostic']}。可选窗复核或登记重测")
    m['review']=new
    doc['history'].append(dict(revision=len(doc['history'])+1,id=ident,before=old,after=new))

def groups(doc):
    group=defaultdict(list)
    for m in doc['members'].values():
        key=tuple(m[k] for k in COHORT)
        group[key].append(result(m))
    for key, rows in group.items():
        for name,subset in (("all",rows),("accepted",[r for r in rows if r['status']=='accept'])):
            for metric in METRICS:
                vals=[r[metric] for r in subset if r[metric] is not None]
                yield dict(zip(COHORT,key))|dict(population=name,metric=metric,n=len(vals),
                    mean=statistics.fmean(vals) if vals else None,
                    sd=statistics.stdev(vals) if len(vals)>1 else None)

def digest(doc):
    return hashlib.sha256(json.dumps(doc,sort_keys=True,ensure_ascii=False,allow_nan=False,
                                    separators=(',',':')).encode()).hexdigest()

def write_session(doc, path):
    bundle={"sha256":digest(doc),"document":doc}
    with tempfile.NamedTemporaryFile('w',dir=path.parent,encoding='utf-8',delete=False) as tmp:
        dest=Path(tmp.name)
        try:
            json.dump(bundle,tmp,ensure_ascii=False,indent=1,allow_nan=False)
            tmp.write('\n')
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(dest,path)
        finally:
            dest.unlink(missing_ok=True)

def read_session(path):
    try:
        env=json.loads(path.read_text(encoding='utf-8'))
        doc=env['document']
        if doc['format']!='strip-break/1' or env['sha256']!=digest(doc):
            raise Invalid("档案校验失败，使用上个完整版本或重新导入")
        for m in doc['members'].values():
            result(m)
        return doc
    except (KeyError,TypeError,IndexError,json.JSONDecodeError) as e:
        raise Invalid("档案结构不完整") from e
