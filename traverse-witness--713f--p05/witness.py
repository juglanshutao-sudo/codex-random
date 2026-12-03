#!/usr/bin/env python3
"""Traverse Witness — Survex NORMAL 测段重测工单。Python 3.10+ 标准库。"""
import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import sys


class SurveyError(ValueError):
    pass


FIELDS = ("from", "to", "tape", "compass", "clino")
LENGTH = {"metres": 1, "meters": 1, "feet": .3048}
ANGLE = {"degrees": 1, "grads": .9}
STATION = re.compile(r"[a-zA-Z0-9_-]+\Z")
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


@dataclass(frozen=True)
class Shot:
    line: int
    start: str
    end: str
    enu: tuple
    length: float
    raw: str


def parse(source):
    fields = FIELDS
    unit = dict(tape=1., compass=1., clino=1.)
    shots = []
    for line, raw in enumerate(source.splitlines(), 1):
        tokens = raw.partition(";")[0].split()
        words = [token.lower() for token in tokens]
        if not words:
            continue
        try:
            if words[0] == "*data":
                columns = words[2:]
                if words[1:2] != ["normal"] or sorted(columns) != sorted(FIELDS):
                    raise ValueError("需要 *data normal 及 from/to/tape/compass/clino 各一列")
                fields = columns
            elif words[0] == "*units":
                if len(words) < 3:
                    raise ValueError("需要 *units 量名 单位")
                for name in words[1:-1]:
                    allowed = LENGTH if name == "tape" else ANGLE if name in ("clino","compass") else {}
                    if words[-1] not in allowed:
                        raise ValueError("不支持的单位或测量字段：" + " ".join(words[1:]))
                    unit[name] = allowed[words[-1]]
            elif words[0].startswith("*"):
                raise ValueError("超出支持范围的指令 " + words[0])
            else:
                if len(words) != 5:
                    raise ValueError("测段需要五列")
                row = dict(zip(fields,tokens))
                a, b = row["from"], row["to"]
                if any(not STATION.fullmatch(s) or s == "-" for s in (a,b)):
                    raise ValueError("需要普通有名测站（字母、数字、下划线或连字符）")
                a, b = a.lower(), b.lower()
                if a == b:
                    raise ValueError("两端测站相同")
                if not all(NUMBER.fullmatch(row[k]) for k in FIELDS[2:]):
                    raise ValueError("测量值须使用 ASCII 十进制小数")
                length, az, inc = (float(row[k])*unit[k] for k in ("tape","compass","clino"))
                if not all(map(math.isfinite,(length,az,inc))):
                    raise ValueError("测量值必须有限")
                if not (0 <= length <= 1e7 and 0 <= az <= 360 and -90 <= inc <= 90):
                    raise ValueError("长度须在 0 到 1e7 米之间，方位须在 0 到 360 度之间，倾角须在 ±90 度内")
                az, inc = map(math.radians,(az,inc))
                flat = length*math.cos(inc)
                shots.append(Shot(line,a,b,(flat*math.sin(az),flat*math.cos(az),
                                             length*math.sin(inc)),length,raw))
        except ValueError as error:
            raise SurveyError(f"行 {line}：{error}") from error
    if not shots:
        raise SurveyError("没有可分析的测段")
    return shots


def forest(shots):
    """定向生成林。多次观测同一对测站时，用源行而非站对作为边标识。"""
    groups = {}
    tree = defaultdict(list)
    chords = []
    def root(a):
        groups.setdefault(a,a)
        while a != groups[a]:
            groups[a] = groups[groups[a]]
            a = groups[a]
        return a
    for s in shots:
        a,b = root(s.start), root(s.end)
        if a == b:
            chords.append(s)
        else:
            groups[b] = a
            tree[s.start].append((s.end,s,1))
            tree[s.end].append((s.start,s,-1))
    components = defaultdict(list)
    for s in shots:
        components[root(s.start)].append(s)
    chord_set = {s.line for s in chords}
    for edges in components.values():
        extra = [s for s in edges if s.line in chord_set]
        parents = {}
        start = edges[0].start
        parents[start] = (None,None,0,0)
        queue = deque([start])
        while queue:
            a = queue.popleft()
            for b,s,sign in tree[a]:
                if b not in parents:
                    parents[b] = (a,s,sign,parents[a][3]+1)
                    queue.append(b)
        cycles = []
        for s in extra:
            # Forward along chord; ascend from its end to common ancestor, then descend.
            a,b = s.end,s.start
            left,right = [],[]
            while a != b:
                if parents[a][3] >= parents[b][3]:
                    a,edge,sign,_ = parents[a]
                    left.append((edge,-sign))
                else:
                    b,edge,sign,_ = parents[b]
                    right.append((edge,sign))
            cycles.append([(s,1)]+left+right[::-1])
        yield edges,cycles


def factor(matrix):
    size = len(matrix)
    lower = [[0.]*size for _ in range(size)]
    for i,row in enumerate(matrix):
        for j in range(i+1):
            value = row[j]-sum(x*y for x,y in zip(lower[i][:j],lower[j][:j]))
            lower[i][j] = math.sqrt(value) if i == j else value/lower[j][j]
    return lower


def whiten(lower,vector):
    result = []
    for row,b in zip(lower,vector):
        result.append((b-sum(x*y for x,y in zip(row,result)))/row[len(result)])
    return result


def dot(a,b):
    return math.fsum(x*y for x,y in zip(a,b))


def shot_record(s):
    return {"line":s.line,"from":s.start,"to":s.end,"raw":s.raw,"enu_m":s.enu}


def rank_candidates(candidates,energy):
    candidates.sort(key=lambda c:(c["after_sse_m2"], c["line"]))
    # Dense ranking, retain near-equality from floating arithmetic.
    anchor = None
    rank = 0
    for c in candidates:
        if anchor is None or abs(c["after_sse_m2"]-anchor)>max(1e-20,1e-10*energy):
            anchor = c["after_sse_m2"]
            rank += 1
        c["rank"] = rank
    candidates.sort(key=lambda c:(c["rank"],c["line"]))


def fit_system(edges,cycles,tolerance):
    n = len(cycles)
    cols = defaultdict(list)
    closures,certificates = [],[]
    for i,cycle in enumerate(cycles):
        value = [math.fsum(sign*s.enu[d] for s,sign in cycle) for d in range(3)]
        closures.append(value)
        for s,sign in cycle:
            cols[s.line].append((i,sign))
        certificates.append({"id":f"C{i+1}", "signed_lines":[sign*s.line for s,sign in cycle],
                             "enu_m":value, "length_m":sum(s.length for s,_ in cycle),
                             "misclosure_m":math.hypot(*value)})
    gram = [[0]*n for _ in range(n)]
    for col in cols.values():
        for i,x in col:
            for j,y in col:
                gram[i][j] += x*y
    lower = factor(gram)
    observed = [whiten(lower,axis) for axis in zip(*closures)]
    energy = sum(dot(x,x) for x in observed)
    rms = math.sqrt(energy/n)
    fits = {}
    candidates = []
    for s in edges:
        record = shot_record(s)
        col = cols[s.line]
        # Canonical direction groups lines which are indistinguishable in cycle space.
        orientation = col[0][1]
        key = tuple((i,sign*orientation) for i,sign in col)
        if key not in fits:
            column = dict(key)
            z = whiten(lower,[column.get(i,0) for i in range(n)])
            norm = dot(z,z)
            delta = [-dot(z,axis)/norm for axis in observed]
            remaining = sum(math.fsum((y+x*t)**2 for y,x in zip(axis,z))
                            for axis,t in zip(observed,delta))
            fits[key] = (delta,remaining,math.sqrt(norm)*math.hypot(*delta))
        delta,remaining,explained_m = fits[key]
        record.update(delta_enu_m=[orientation*d for d in delta],after_sse_m2=remaining,explained_m=explained_m,
                      explained_fraction=max(0.,1-remaining/energy) if energy > 1e-24 else None,
                      cycle_signature=[orientation*(i+1)*sign for i,sign in key])
        candidates.append(record)
    rank_candidates(candidates,energy)
    peak = max((v["explained_m"] for v in candidates), default=0.)
    return {"status":"below_threshold" if max(rms,peak) <= tolerance else "review",
            "rms_m":rms,"peak_explained_m":peak,"sse_m2":energy,"cycles":certificates,
            "candidates":candidates}


def loop_systems(cycles):
    """Cycles linked transitively by shared legs form a loop system."""
    parent = list(range(len(cycles)))
    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    first = {}
    for i,cycle in enumerate(cycles):
        for shot,_ in cycle:
            j = first.setdefault(shot.line, i)
            a,b = root(i),root(j)
            parent[a] = b
    systems = defaultdict(list)
    for i,cycle in enumerate(cycles):
        systems[root(i)].append(cycle)
    return list(systems.values())


def inspect_component(edges,cycles,tolerance):
    station_names = sorted({name for s in edges for name in (s.start,s.end)})
    systems, snapshots, certs, candidates = [], [], [], []
    constrained = set()
    for group in loop_systems(cycles):
        mapped = {s.line:s for loop in group for s,_ in loop}
        ordered = [mapped[line] for line in sorted(mapped)]
        if len(group)>128:
            raise SurveyError(f"含行 {ordered[0].line} 的环系超过 128 个独立环")
        local = fit_system(ordered,group,tolerance)
        system_id = f"S{len(systems)+1}"
        offset = len(certs)
        for k,c in enumerate(local["cycles"],offset+1):
            c.update(id=f"C{k}",system=system_id)
        for row in local["candidates"]:
            row.update(system=system_id,system_rank=row["rank"],
                       system_after_sse_m2=row["after_sse_m2"],
                       system_explained_fraction=row["explained_fraction"])
            row["cycle_signature"] = [(1 if i>0 else -1)*(abs(i)+offset)
                                      for i in row["cycle_signature"]]
        systems.append({"id":system_id,"cycles":[c["id"] for c in local["cycles"]],
                        "legs":len(ordered),"sse_m2":local["sse_m2"],"rms_m":local["rms_m"],
                        "status":local["status"],"peak_explained_m":local["peak_explained_m"],
                        "first_group_lines":[r["line"] for r in local["candidates"] if r["rank"]==1]})
        snapshots.append(local)
        certs.extend(local["cycles"])
        constrained.update(mapped)
    energies = [s["sse_m2"] for s in systems]
    total = math.fsum(energies)
    # Prefix/suffix sums avoid subtracting a high-energy system from the total.
    suffix = [0.]*(len(energies)+1)
    for i in range(len(energies)-1,-1,-1):
        suffix[i] = energies[i]+suffix[i+1]
    prefix = 0.
    for i,local in enumerate(snapshots):
        other = prefix+suffix[i+1]
        for row in local["candidates"]:
            row["after_sse_m2"] = row["system_after_sse_m2"]+other
            row["explained_fraction"] = min(1.,row["explained_m"]**2/total) if total>1e-24 else None
            candidates.append(row)
        prefix += energies[i]
    rank_candidates(candidates,total)
    bridges = [shot_record(s) for s in edges if s.line not in constrained]
    return {"component":station_names[0],"stations":station_names,"legs":len(edges),
            "independent_cycles":len(cycles),"systems":systems,
            "status":"no_loop" if not systems else "review" if any(
                s["status"]=="review" for s in systems) else "below_threshold",
            "peak_explained_m":max((s["peak_explained_m"] for s in systems),default=0.),
            "rms_m":math.sqrt(total/len(cycles)) if cycles else None,"sse_m2":total,
            "cycles":certs,"candidates":candidates,"bridges":bridges}


def analyze(data,name,tolerance):
    if not math.isfinite(tolerance) or tolerance < 0:
        raise SurveyError("阈值须为有限非负数")
    shots = parse(data.decode("utf-8-sig"))
    return {"schema":"traverse-witness/2","source":name,"sha256":hashlib.sha256(data).hexdigest(),
            "threshold_m":tolerance, "components":[inspect_component(s,c,tolerance)
                                                   for s,c in forest(shots)]}


def show_vector(vals):
    return " / ".join(f"{v:+.3f}" for v in vals)


def render(report):
    rows = [f'# 洞测重测工单 · {report["source"]}',"",
            f'源文件 SHA-256 `{report["sha256"]}`',"",
            f'复核阈值 {report["threshold_m"]:.4g} m。向量按东 / 北 / 上排列。']
    status = {"review":"优先复核", "below_threshold":"闭合量在阈值内", "no_loop":"无闭环约束"}
    for g in report["components"]:
        rows += ["",f'## 分量 {g["component"]} · {status[g["status"]]}',"",
                 f'{len(g["stations"])} 站，{g["legs"]} 段，{g["independent_cycles"]} 个独立环。']
        if g["cycles"]:
            rows += [f'按独立环均方根 {g["rms_m"]:.4f} m，单段最多可解释 {g["peak_explained_m"]:.4f} m（解释平方和的平方根）。', "", "### 闭环证书","",
                     "正行号沿测量方向，负行号反向。逐条相加得到闭合向量。",""]
            for c in g["cycles"]:
                path = " ".join(f"{x:+d}" for x in c['signed_lines'])
                rows.append(f'- {c["id"]} · `{path}` · 东北上 {show_vector(c["enu_m"])} m · 模长 {c["misclosure_m"]:.3f} m')
        if g["status"] == "review":
            rows += ["","### 外业复核顺序","",
                     "共用测段的环归入同一环系。各环系单独出单，所在分量的总余差保留在 JSON。"]
            by_system = defaultdict(list)
            for c in g["candidates"]:
                by_system[c["system"]].append(c)
            for group in g["systems"]:
                if group["status"] != "review":
                    continue
                top = group["first_group_lines"]
                rows += ["", f'**环系 {group["id"]}** · {", ".join(group["cycles"])} · 均方根 {group["rms_m"]:.4f} m。',
                         "首组行号 " + "、".join(map(str,top)) +
                         ("。闭合证据对这些段给出同等分数，需对照手簿或独立再测。" if len(top)>1
                          else "。优先核对原手簿、仪器方向和转录，再决定是否重测。"),
                         "","|环内顺位|行|原记录|拟加改正 东/北/上 (m)|环系删段后余差平方和 (m²)|",
                         "|---:|---:|---|---|---:|"]
                for c in sorted(by_system[group["id"]],key=lambda r:(r["system_rank"],r["line"])):
                    raw = c["raw"].split(";")[0].strip()
                    rows.append(f'|{c["system_rank"]}|{c["line"]}|`{raw}`|{show_vector(c["delta_enu_m"])}|{c["system_after_sse_m2"]:.5f}|')
        if g["bridges"]:
            rows += ["","### 无法凭闭环核对的桥段",""]
            rows.extend(f'- 行 {c["line"]} · {c["from"]} → {c["to"]}'
                        for c in g["bridges"])
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey",type=Path, help="UTF-8 Survex NORMAL 文件")
    parser.add_argument("--format",choices=("md","json"),default="md")
    parser.add_argument("--threshold",type=float,default=.01,help="环系 RMS 或单段解释量复核阈值（米，默认 0.01）")
    args = parser.parse_args()
    try:
        report = analyze(args.survey.read_bytes(),args.survey.name,args.threshold)
        print(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
              if args.format == "json" else render(report))
    except (OSError,ValueError) as error:
        parser.exit(2,f"{args.survey}: {error}\n")


if __name__ == "__main__":
    main()
