"""IOF 3.0 CourseData. Directed segment multiplicity with assignment provenance."""
from collections import Counter, defaultdict
import hashlib
import xml.etree.ElementTree as ET

NS = "{http://www.orienteering.org/datastandard/3.0}"
LIMIT = 8 * 1024 * 1024

def children(node, tag):
    return node.findall(NS + tag)

def value(node, tag):
    return (node.findtext(NS + tag) or "").strip()

def number(text):
    try:
        n = int(text)
        return n if n > 0 else 0
    except ValueError:
        return 0

def course_row(course, registry):
    name = value(course, "Name")
    family = value(course, "CourseFamily")
    route = []
    errors = []
    types = []
    for i, item in enumerate(children(course, "CourseControl"), 1):
        codes = [(c.text or "").strip() for c in children(item, "Control")]
        if len(codes) != 1 or not codes[0]:
            errors.append(f"站序 {i} 含备选点或缺少点号")
            continue
        code = codes[0]
        if registry and len(registry.get(code, [])) != 1:
            errors.append(f"站序 {i} 的点号 {code} 在点表中缺失或重复")
        if item.get("randomOrder", "false") not in ("false","0") or children(item, "Score"):
            errors.append(f"站序 {i} 允许自由顺序或积分")
        route.append(code)
        types.append(item.get("type") or (registry.get(code) or ["Control"])[0])
    if len(route) < 2 or types[:1] != ["Start"] or types[-1:] != ["Finish"]:
        errors.append("路线缺少明确的起点、终点或站序")
    if "Start" in types[1:] or "Finish" in types[:-1]:
        errors.append("含途中换图/多起终点，需另定跨图边界")
    return {"name":name,"family":family,"route":route,"errors":errors}

def read_xml(raw):
    if len(raw) > LIMIT:
        raise ValueError("文件超过 8 MiB，请按比赛阶段拆分")
    if b"<!DOCTYPE" in raw.upper().replace(b"\x00",b""):
        raise ValueError("仅接受不含 DTD 的 CourseData")
    try:
        root = ET.fromstring(raw)
    except (ET.ParseError, LookupError, UnicodeError) as e:
        raise ValueError(f"XML 读取失败：{e}") from e
    if root.tag != NS+"CourseData" or root.get("iofVersion") != "3.0":
        raise ValueError("需要 IOF 3.0 CourseData XML")
    races = []
    for ri,race in enumerate(children(root,"RaceCourseData"),1):
        registry = defaultdict(list)
        for ctrl in children(race,"Control"):
            registry[value(ctrl,"Id")].append(ctrl.get("type","Control"))
        courses = [course_row(c,registry) for c in children(race,"Course")]
        teams = []
        for ti,t in enumerate(children(race,"TeamCourseAssignment"),1):
            team = {"key":f"R{ri}T{ti}","bib":value(t,"BibNumber"),"name":value(t,"TeamName"),
                    "class":value(t,"ClassName"),"maps":[],"errors":[]}
            if not team["bib"] and not team["name"]:
                team["errors"].append("分派记录缺少队号和队名")
            slots = defaultdict(list)
            for mi,m in enumerate(children(t,"TeamMemberCourseAssignment"),1):
                leg = number(value(m,"Leg"))
                order = number(value(m,"LegOrder")) if children(m,"LegOrder") else 1
                prefix = f"分派 {mi}（{leg}.{order}）"
                if not leg or not order:
                    team["errors"].append(prefix+" 棒次或并行序号缺失/无效")
                slots[leg].append(order)
                name, family = value(m,"CourseName"), value(m,"CourseFamily")
                candidates = [c for c in courses if (name or family) and (not name or c["name"]==name) and (not family or c["family"]==family)]
                entry = {"leg":leg,"order":order,"course":name,"family":family,"route":[]}
                if len(candidates)!=1:
                    team["errors"].append(f"{prefix} 路线引用 {family}/{name} 命中 {len(candidates)} 条")
                else:
                    c = candidates[0]
                    entry.update(course=c["name"],family=c["family"],route=c["route"])
                    team["errors"].extend(prefix+" "+msg for msg in c["errors"])
                team["maps"].append(entry)
            if not slots:
                team["errors"].append("没有队员分图")
            if sorted(slots) != list(range(1,len(slots)+1)):
                team["errors"].append("棒次不连续")
            for leg,orders in slots.items():
                if sorted(orders)!=list(range(1,len(orders)+1)):
                    team["errors"].append(f"第 {leg} 棒并行序号重复或不连续")
            team["maps"].sort(key=lambda m:(m["leg"],m["order"]))
            teams.append(team)
        races.append({"index":ri,"number":race.get("raceNumber",""),"courses":len(courses),"teams":teams})
    if not races or not any(r["teams"] for r in races):
        raise ValueError("文件中没有可核对的 TeamCourseAssignment")
    event = root.find(NS+"Event")
    return {"event":value(event,"Name") if event is not None else "", "sha256":hashlib.sha256(raw).hexdigest(),
            "creator":root.get("creator",""),"races":races}

def shape(team):
    return tuple(sorted(Counter(m["leg"] for m in team["maps"]).items()))

def families(team):
    return tuple(sorted(set(m["family"] for m in team["maps"])))

def occurrences(team):
    out = defaultdict(list)
    for m in team["maps"]:
        for i,(start,end) in enumerate(zip(m["route"],m["route"][1:]),1):
            out[start,end].append({"leg":m["leg"],"order":m["order"],"course":m["course"],"family":m["family"],"segment":i})
    return out

def audit(raw, selected=None, reference=None):
    doc = read_xml(raw)
    index = {t["key"]:(r,t) for r in doc["races"] for t in r["teams"]}
    for key in [*(selected or []), *([reference] if reference else [])]:
        if key not in index:
            raise ValueError("没有记录 "+key)
    if selected and len(set(selected))!=len(selected):
        raise ValueError("可比组含重复记录")
    if selected and reference and reference not in selected:
        raise ValueError("基准队不在所选组内")
    result = {"format":"relay-proof/1","event":doc["event"],"sha256":doc["sha256"],"creator":doc["creator"],
              "selection":selected or [],"reference":reference,"races":[{k:v for k,v in r.items() if k!="teams"} for r in doc["races"]],"groups":[]}
    groups = defaultdict(list)
    for key,(r,t) in index.items():
        if selected and key not in selected:
            continue
        signature = (r["index"], t["class"], shape(t), families(t))
        groups[signature if not selected else "operator"].append(t)
    if selected:
        sig = {(index[k][0]["index"],index[k][1]["class"],shape(index[k][1])) for k in selected}
        if len(sig)!=1:
            raise ValueError("所选记录的比赛阶段、班组或并行人数不一致，请分开核查")
    for bucket in groups.values():
        identifiers = Counter((t["bib"],"" if t["bib"] else t["name"]) for t in bucket)
        for t in bucket:
            if identifiers[t["bib"],"" if t["bib"] else t["name"]] > 1:
                t["errors"].append("本组队号或替代队名重复，请先核对分派记录")
        base = next((t for t in bucket if t["key"]==reference),next((t for t in bucket if not t["errors"]),bucket[0]))
        if reference and not selected and base["key"]!=reference:
            continue
        ref = occurrences(base)
        group = {"race":index[base["key"]][0]["index"],"class":base["class"],"shape":list(map(list,shape(base))),
                 "families":sorted(set(f for t in bucket for f in families(t))),"base":base["key"],"manual":bool(selected),"teams":[]}
        for team in bucket:
            reasons = list(team["errors"])
            if base["errors"] and team!=base:
                reasons.append("基准队资料不完整："+base["key"])
            if len(bucket)<2:
                reasons.append("本组仅一份分派，无法互证")
            diff = []
            actual = occurrences(team)
            if not reasons:
                for edge in sorted(ref.keys()|actual.keys()):
                    want,got = ref.get(edge,[]),actual.get(edge,[])
                    if len(want)!=len(got):
                        diff.append({"from":edge[0],"to":edge[1],"expected":len(want),"actual":len(got),
                                     "delta":len(got)-len(want),"reference_hits":want,"team_hits":got})
            group["teams"].append({**team,"status":"incomplete" if reasons else "difference" if diff else "baseline" if team==base else "match",
                                   "reasons":reasons,"segments":sum(map(len,actual.values())),"differences":diff})
        result["groups"].append(group)
    return result
