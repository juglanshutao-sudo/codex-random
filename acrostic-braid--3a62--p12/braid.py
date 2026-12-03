"""The literary constraints and exact, least-change composition engine."""
from collections import Counter
from functools import lru_cache
from itertools import islice
import re
import unicodedata


class DraftError(ValueError):
    pass


class SearchLimit(DraftError):
    pass


def letters(text):
    """One alphanumeric Unicode code point is one hidden character."""
    return "".join(c for c in text if c.isalnum())


def short(value, label, limit, empty=False):
    if (not isinstance(value, str) or (not empty and not value.strip())
            or len(value) > limit or any(unicodedata.category(c).startswith("C") or unicodedata.category(c) in ("Zl","Zp") for c in value)):
        raise DraftError(f"{label} 须为单行文字，最长 {limit} 字符")
    return value


def marker(value, label, limit):
    short(value,label,limit)
    canonical=unicodedata.normalize("NFKC",value).strip()
    if value!=canonical:
        raise DraftError(f"{label} 含边缘空白或非规范字符，请改用「{canonical}」并合并同名标记")
    return value


def require(condition, message):
    if not condition:
        raise DraftError(message)


def validate(d):
    require(isinstance(d,dict) and d.get("format")=="shuang-an/1", "创作文件格式应为 shuang-an/1")
    for field, bound in (("title",32), ("address",60), ("signature",48)):
        short(d.get(field),field,bound,empty=field!="title")
    for field in ("head","tail"):
        msg=short(d.get(field), field, 16)
        require(letters(msg)==msg, "暗句只接受汉字、其他字母及数字")
    n=len(d["head"])
    require(n==len(d["tail"]), "两道暗句应等长")
    bank=d.get("bank")
    require(isinstance(bank,list) and len(bank)<=160,"词行库应为至多 160 条的列表")
    ids=set()
    for row in bank:
        require(isinstance(row,dict),"词行须为对象")
        rid=short(row.get("id"),"行号 ID",24)
        require(re.fullmatch(r"[A-Za-z0-9_-]+",rid) and rid not in ids, f"重复或非法的 ID {rid}")
        ids.add(rid)
        text=short(row.get("text"),f"{rid} 正文",96)
        require(bool(letters(text)), f"{rid} 正文没有可提取的字")
        marker(row.get("image"),f"{rid} 主物象",18)
        tags=row.get("tags")
        require(isinstance(tags,list) and len(tags)<=4, f"{rid} 意群应为至多四个标签")
        for tag in tags:
            marker(tag,f"{rid} 意群",16)
        require(len(set(tags))==len(tags), f"{rid} 意群重复")
    caps=d.get("budgets")
    require(isinstance(caps,dict) and len(caps)<=24,"意群预算应为至多 24 项的对象")
    for tag,cap in caps.items():
        marker(tag,"预算意群",16)
        require(type(cap) is int and 0<=cap<=16, "预算须为 0 至 16 的整数")
    locks=d.get("locks")
    require(isinstance(locks,dict),"锁行须为对象")
    for pos,rid in locks.items():
        require(isinstance(pos,str) and pos in {str(i+1) for i in range(n)}, f"锁行位置越界 {pos}")
        require(isinstance(rid,str) and rid in ids,f"锁行 {pos} 指向未知 ID {rid}")
    chosen=d.get("chosen")
    require(isinstance(chosen,list) and len(chosen)==n,"chosen 须为逐行的 ID 或 null")
    for rid in chosen:
        require(rid is None or (isinstance(rid,str) and rid in ids),"chosen 中有未知 ID")


def domains(d):
    return [[r for r in d["bank"]
             if (letters(r["text"])[0],letters(r["text"])[-1])==(a,b)
             and (str(i+1) not in d["locks"] or d["locks"][str(i+1)]==r["id"])]
            for i,(a,b) in enumerate(zip(d["head"],d["tail"]))]


def plans(d, rows=None, *, best=True, node_limit=180000, take=1):
    """Enumerate up to take plans in the first feasible change budget."""
    choices=domains(d)
    rows=range(len(choices)) if rows is None else rows
    order=sorted(rows,key=lambda i:(len(choices[i]),i))
    chosen=d["chosen"]
    for i in order:
        choices[i].sort(key=lambda r:(chosen[i]!=r["id"],r["id"]))
    def cost(i,r):
        return int(chosen[i] is not None and chosen[i]!=r["id"])
    # Keys that occur in only one row never need to enter the state.
    incidence=Counter()
    def keys(r):
        return {("物象",r["image"]),("行文",letters(r["text"]))}
    for i in order:
        incidence.update({k for r in choices[i] for k in keys(r)})
    recurring={k for k,freq in incidence.items() if freq>1}
    caps=d["budgets"]
    cap_tags=sorted(caps)
    costs={r["id"]:tuple(int(tag in r["tags"]) for tag in cap_tags) for r in d["bank"]}
    seen_nodes=0

    def advances(step,used,counts,left):
        i=order[step]
        for r in choices[i]:
            change=cost(i,r)
            contested=keys(r)&recurring
            if change>left or used&contested:
                continue
            totals=tuple(a+b for a,b in zip(counts,costs[r["id"]]))
            if any(v>caps[tag] for tag,v in zip(cap_tags,totals)):
                continue
            yield r["id"],(step+1,used|contested,totals,left-change)

    @lru_cache(maxsize=24000)
    def possible(step,used,counts,left):
        nonlocal seen_nodes
        seen_nodes+=1
        if seen_nodes>node_limit:
            raise SearchLimit("搜索达到本次上限，结论未定。请缩小词行库、减少同首尾备句或锁住部分行后重试。")
        if step==len(order):
            return True
        return any(possible(*state) for _,state in advances(step,used,counts,left))

    def paths(step,used,counts,left):
        if step==len(order):
            yield ()
            return
        for rid,state in advances(step,used,counts,left):
            if possible(*state):
                for suffix in paths(*state):
                    yield (rid,)+suffix

    low=sum(1 for i in order if chosen[i] and all(r["id"]!=chosen[i] for r in choices[i]))
    budgets=range(low,len(order)+1) if best else (len(order),)
    for limit in budgets:
        start=(0,frozenset(),(0,)*len(cap_tags),limit)
        if possible(*start):
            for solution in islice(paths(*start),take):
                yield dict(zip(order,solution))
            return


def compose(d, rows=None, *, best=True, node_limit=180000):
    return next(plans(d,rows,best=best,node_limit=node_limit),None)


def witness(d):
    """Produce an inclusion-minimal (not necessarily minimum-size) unsatisfiable set."""
    core=list(range(len(d["head"])))
    for i in core[:]:
        subset=[j for j in core if j!=i]
        if compose(d,subset,best=False) is None:
            core=subset
    options=domains(d)
    rows=[]
    forced_images=Counter()
    forced_tags=Counter()
    for i in core:
        items=options[i]
        if items:
            images={r["image"] for r in items}
            if len(images)==1:
                forced_images.update(images)
            forced_tags.update(set.intersection(*(set(r["tags"]) for r in items)))
        rows.append(dict(row=i+1,head=d["head"][i],tail=d["tail"][i],
                         lock=d["locks"].get(str(i+1)),candidates=[
                             {k:r[k] for k in ("id","image","tags")} for r in items]))
    reasons=[f"第 {row['row']} 行没有同时满足首尾与锁定的词行" for row in rows if not row["candidates"]]
    reasons += [f"物象「{k}」被 {n} 行同时占用，上限 1" for k,n in forced_images.items() if n>1]
    reasons += [f"意群「{k}」至少占 {n} 行，预算 {d['budgets'][k]}" for k,n in forced_tags.items()
                if k in d["budgets"] and n>d["budgets"][k]]
    return dict(status="无解",rows=rows,budgets=d["budgets"],reason=reasons or ["候选的行文、物象与意群同时受限；此组无可行分配"],
                minimality="去掉其中任意一行，该组即可完成。")


def check(d, solution):
    """Independently extract the reader-facing columns from the chosen surface lines."""
    by_id={r["id"]:r for r in d["bank"]}
    rows=[by_id[solution[i]] for i in range(len(d["head"]))]
    head="".join(letters(r["text"])[0] for r in rows)
    tail="".join(letters(r["text"])[-1] for r in rows)
    usage=Counter(tag for r in rows for tag in r["tags"])
    valid=(head==d["head"] and tail==d["tail"]
           and len({r["image"] for r in rows})==len(rows)
           and len({letters(r["text"]) for r in rows})==len(rows)
           and all(usage[tag]<=cap for tag,cap in d["budgets"].items())
           and all(rows[int(i)-1]["id"]==rid for i,rid in d["locks"].items()))
    require(valid,"校验失败：首尾字、锁行、复用或意群预算有误")
    return dict(title=d["title"],head=head,tail=tail,lines=rows,locks=d["locks"],
                usage=dict(sorted(usage.items())),budgets=d["budgets"])
