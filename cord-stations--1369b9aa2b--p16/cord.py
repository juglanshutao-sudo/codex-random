"""连续三次 Bézier 路径的绝对里程定位，Python 3.10+，仅标准库。"""
import argparse
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import heapq
import itertools
import json
from math import isqrt
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from outputs import publish


def unique_fields(pairs):
    result = {}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"输入 JSON 字段重复：{key}")
        result[key] = value
    return result


def number(raw):
    text = str(raw)
    if len(text) > 90 or not re.fullmatch(r'[+-]?\d+(?:/\d+|(?:\.\d+)?(?:[eE][+-]?\d{1,2})?)?', text):
        raise ValueError(f"需填写十进制数或分数，收到 {text[:30]!r}")
    try:
        return F(text)
    except ZeroDivisionError as exc:
        raise ValueError("分母不能为零") from exc


def parse(data):
    if not isinstance(data, dict):
        raise ValueError("输入需为 JSON 对象")
    unit = data.get("unit")
    if not isinstance(unit, str) or not 1 <= len(unit.strip()) <= 24 or not unit.isprintable():
        raise ValueError("unit 需为 1 至 24 个可打印字符")
    tol = number(data.get("tolerance"))
    if tol <= 0:
        raise ValueError("tolerance 必须为正")
    paths = data.get("segments")
    if not isinstance(paths, list) or not 1 <= len(paths) <= 256:
        raise ValueError("segments 需为 1 至 256 段")
    curves = []
    for i, path in enumerate(paths):
        if not isinstance(path, list) or len(path) != 4 or not all(
            isinstance(p, list) and len(p) == 2 for p in path
        ):
            raise ValueError(f"段 {i+1} 需要四个平面控制点")
        curve = tuple(tuple(map(number, p)) for p in path)
        if curves and curve[0] != curves[-1][-1]:
            raise ValueError(f"段 {i+1} 起点与前段终点不连续")
        curves.append(curve)
    targets = data.get("stations")
    if not isinstance(targets, list) or not 1 <= len(targets) <= 256:
        raise ValueError("stations 需为 1 至 256 个绝对距离")
    return curves, [number(s) for s in targets], tol, unit


def midpoint(p, q):
    return tuple((a+b)/2 for a, b in zip(p, q))


def split(p):
    a, b, c = (midpoint(x,y) for x,y in zip(p, p[1:]))
    d, e = midpoint(a,b), midpoint(b,c)
    f = midpoint(d,e)
    return (p[0],a,d,f), (f,e,c,p[3])


def distance(p, q, grid):
    sq = sum((a-b)**2 for a,b in zip(p,q))
    n, d = sq.as_integer_ratio()
    sn, sd = isqrt(n), isqrt(d)
    if sn*sn == n and sd*sd == d:
        val = F(sn, sd)
        return val, val
    k = isqrt(n*grid**2 // d)
    return F(k,grid), F(k+1,grid)


@dataclass(frozen=True)
class Leaf:
    seg: int
    a: F
    b: F
    p: tuple
    lo: F
    hi: F

    @classmethod
    def build(cls, seg, a, b, p, grid):
        lo = distance(p[0],p[3],grid)[0]
        hi = sum(distance(x,y,grid)[1] for x,y in zip(p,p[1:]))
        return cls(seg,a,b,p,lo,hi)

    def halves(self, grid):
        m = (self.a+self.b)/2
        left, right = split(self.p)
        return (Leaf.build(self.seg,self.a,m,left,grid),
                Leaf.build(self.seg,m,self.b,right,grid))


def base_partition(curves, tol, budget, grid):
    serial = itertools.count()
    queue = []
    gap = 0
    def push(leaf):
        heapq.heappush(queue,(leaf.lo-leaf.hi,next(serial),leaf))
    for seg, p in enumerate(curves,1):
        leaf = Leaf.build(seg,F(0),F(1),p,grid)
        push(leaf)
        gap += leaf.hi-leaf.lo
    while gap > tol/8 and len(queue) < budget:
        neg_gap, _, leaf = heapq.heappop(queue)
        gap += neg_gap
        for child in leaf.halves(grid):
            push(child)
            gap += child.hi-child.lo
    return sorted((x[2] for x in queue),key=lambda leaf:(leaf.seg,leaf.a))


def prefixes(leaves):
    lo, hi = [F(0)], [F(0)]
    for leaf in leaves:
        lo.append(lo[-1]+leaf.lo)
        hi.append(hi[-1]+leaf.hi)
    return lo,hi


def locate(s, leaves, lo, hi, tol):
    result = {"distance":s}
    if s < 0 or s > hi[-1]:
        return dict(result,status="out_of_range"), set()
    # A leaf is possible iff its start lower bound <= s <= its end upper bound.
    start = max(0,bisect_left(hi,s)-1)
    stop = min(len(leaves),bisect_right(lo,s))
    ranges = {}
    points = []
    todo = set()
    witness = None
    for i in range(start,stop):
        leaf = leaves[i]
        a,b = leaf.a,leaf.b
        hull = leaf.p
        prefix = [lo[i],hi[i]]
        # A nonconstant polynomial curve has strictly positive arc on every
        # interval. Equality may therefore force a single boundary point.
        if leaf.hi and lo[i] == s:
            b = a
            hull = (hull[0],)
        elif leaf.hi and hi[i+1] == s:
            a = b
            hull = (hull[-1],)
            prefix = [lo[i+1],hi[i+1]]
        if leaf.seg not in ranges:
            ranges[leaf.seg] = [a,b]
        else:
            ranges[leaf.seg][1] = b
        points.extend(hull)
        if a != b and leaf.hi > tol/8:
            todo.add(i)
        if witness is None:
            witness = dict(segment=leaf.seg,t=a,point=hull[0],prefix=prefix,
                           residual_upper=max(abs(s-v) for v in prefix))
    x,y = zip(*points)
    box = [min(x),min(y),max(x),max(y)]
    # L1 diameter bounds Euclidean distance without any square-root rounding.
    span = box[2]-box[0]+box[3]-box[1]
    exists = s <= lo[-1]
    reached = exists and span <= tol and witness["residual_upper"] <= tol
    status = "certified" if reached else ("coarse" if exists else "existence_unresolved")
    return dict(result,status=status, parameters=[dict(segment=k,t=v) for k,v in ranges.items()],
                bbox=box,diameter_upper=span,witness=witness), (set() if reached else todo)


def depths(leaves):
    """完整有序二叉划分可由每个叶子的深度重建。"""
    rows = []
    for _,group in itertools.groupby(leaves,key=lambda leaf:leaf.seg):
        rows.append([(leaf.b-leaf.a).denominator.bit_length()-1 for leaf in group])
    return rows


def solve(data, budget=4096, *, proof=None):
    curves, targets, tol, unit = parse(data)
    if type(budget) is not int or not len(curves) <= budget <= 65536:
        raise ValueError("叶预算必须介于输入段数与 65536 之间")
    grid = 10**12*budget*max(1,(tol.denominator+tol.numerator-1)//tol.numerator)
    leaves = base_partition(curves,tol,budget,grid)
    initial = len(leaves)
    if proof is not None:
        proof["base_depths"] = depths(leaves)
    while True:
        lo,hi = prefixes(leaves)
        stations = []
        todo = set()
        for s in targets:
            result, candidates = locate(s,leaves,lo,hi,tol)
            stations.append(result)
            todo.update(candidates)
        if not todo or len(leaves) == budget:
            break
        selected = set(sorted(todo,key=lambda i:(-leaves[i].hi,i))[:budget-len(leaves)])
        leaves = [child for i,leaf in enumerate(leaves)
                  for child in (leaf.halves(grid) if i in selected else [leaf])]
    if proof is not None:
        proof["final_depths"] = depths(leaves)
    return dict(unit=unit,tolerance=tol,total=[lo[-1],hi[-1]],total_width=hi[-1]-lo[-1],
                total_certified=hi[-1]-lo[-1]<=tol,budget=budget,base_leaves=initial,
                leaves=len(leaves),budget_reached=len(leaves)==budget,stations=stations)


def viewport_mapping(curves):
    """Compute the fixed transform before rendering any station or box."""
    points = [p for curve in curves for p in curve]
    xs,ys = zip(*points)
    xmin,ymin = min(xs),min(ys)
    width,height = max(xs)-xmin,max(ys)-ymin
    # An axis with zero extent imposes no limit on isotropic scale.
    limits = [F(available)/span for available,span in ((620,width),(410,height)) if span]
    if limits:
        scale = min(limits)
        origin_x,origin_y = 35,60
    else:
        scale = F(0)
        origin_x,origin_y = 345,265  # center of the drawing area, independent of source coordinates

    def mapped(p):
        # Subtract and scale as rationals; convert only bounded screen coordinates.
        return float(origin_x+(p[0]-xmin)*scale),float(origin_y+(p[1]-ymin)*scale)
    return mapped


def drawing(data, report):
    curves,_,_,unit = parse(data)
    mapped = viewport_mapping(curves)
    root = ET.Element('svg', xmlns="http://www.w3.org/2000/svg",
                      viewBox=f"0 0 780 {535+24*len(report['stations'])}",
                      width="190mm",role="img")
    def tag(name,**attrs):
        return ET.SubElement(root,name,{k:str(v) for k,v in attrs.items()})
    tag("title").text = "曲线里程钉 · 站点校样"
    tag("text",x=24,y=31,**{"font-size":22}).text = f"曲线里程钉  /  {unit}"
    def xy(p):
        x,y = mapped(p)
        return f"{x:.8f},{y:.8f}"
    d = "M"+xy(curves[0][0])+" "+" ".join("C"+" ".join(xy(p) for p in curve[1:]) for curve in curves)
    tag("path",d=d,fill="none",stroke="#164350",**{"stroke-width":2})
    labels={"certified":"已定位","coarse":"粗界","existence_unresolved":"可能越界","out_of_range":"越界"}
    for i,st in enumerate(report["stations"],1):
        if 'witness' in st:
            x,y = mapped(st['witness']['point'])
            if st["status"] != "certified":
                left,top = mapped(st["bbox"][:2])
                right,bottom = mapped(st["bbox"][2:])
                tag("rect",x=left,y=top,width=right-left,height=bottom-top,fill="#edb664",opacity=".35")
            tag("circle",cx=x,cy=y,r=4,fill="#962d17")
            tag("text",x=x+5,y=y-6,**{"font-size":12}).text = str(i)
        tag("text",x=24,y=495+24*i,**{"font-size":16}).text = f"{i:02}    {st['distance']} {unit}    {labels[st['status']]}"
    tag("text",x=24,y=487,**{"font-size":14}).text = "点号对应下表 · 按绘图区缩放 · 图形仅供对照"
    return ET.tostring(root,encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="路径与站距 JSON")
    parser.add_argument("--budget",type=int,default=4096,help="最大叶数（默认 4096）")
    parser.add_argument("--json",type=Path,help="写证书到文件（默认标准输出）")
    parser.add_argument("--svg",type=Path,help="写可打印的站点校样")
    parser.add_argument("--proof",type=Path,help="写独立核验用的细分证明")
    args = parser.parse_args()
    try:
        source = args.input.read_bytes()
        data = json.loads(source.decode("utf8"),parse_float=str,object_pairs_hook=unique_fields)
        proof = ({"format":"cord-partition/1","source_sha256":hashlib.sha256(source).hexdigest()}
                 if args.proof else None)
        report = solve(data,args.budget,proof=proof)
        result = json.dumps(report,ensure_ascii=False,indent=2,default=str)+"\n"
        outputs = []
        if args.svg:
            outputs.append((args.svg,drawing(data,report)+"\n"))
        if args.json:
            outputs.append((args.json,result))
        if args.proof:
            outputs.append((args.proof,json.dumps(proof,separators=(",",":"))+"\n"))
        publish(args.input,outputs)
        if not args.json:
            sys.stdout.write(result)
    except (ValueError,OSError) as exc:
        parser.exit(2,f"输入或输出错误：{exc}\n")

if __name__ == "__main__":
    main()
