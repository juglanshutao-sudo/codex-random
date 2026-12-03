"""只凭原路径、回执与细分深度复核站距。独立单文件，Python 3.10+。"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import json
from math import isqrt
from pathlib import Path
import re


class Invalid(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Invalid(message)


def read_unique(pairs):
    out = {}
    for key,value in pairs:
        require(key not in out,f"重复字段 {key}")
        out[key] = value
    return out


def decode(raw):
    return json.loads(raw,object_pairs_hook=read_unique,parse_float=str)


def source_number(value):
    text = str(value)
    require(len(text)<=90 and re.fullmatch(r'[+-]?\d+(?:/\d+|(?:\.\d+)?(?:[eE][+-]?\d{1,2})?)?',text),"原路径数值非法")
    return F(text)


def curve_patch(points, a, b):
    # 从原三次多项式计算两端函数值/切线，再从 Hermite 形式还原子段控制点。
    def axis(values):
        p,q,r,s = values
        c1 = 3*(q-p)
        c2 = 3*(p-2*q+r)
        c3 = s-3*r+3*q-p
        def at(t):
            return ((c3*t+c2)*t+c1)*t+p
        def slope(t):
            return (3*c3*t+2*c2)*t+c1
        left,right = at(a),at(b)
        h = (b-a)/3
        return [left,left+h*slope(a),right-h*slope(b),right]
    return list(zip(*(axis(axis_values) for axis_values in zip(*points))))


def edge(p,q,grid,upper):
    square = (p[0]-q[0])**2+(p[1]-q[1])**2
    n,d = square.as_integer_ratio()
    rn,rd = isqrt(n),isqrt(d)
    if rn**2 == n and rd**2 == d:
        return F(rn,rd)
    # floor(sqrt(n*d)*grid)/d floored to a grid index.
    idx = isqrt(n*d*grid**2)//d
    return F(idx+int(upper),grid)


@dataclass
class Patch:
    seg: int
    a: F
    b: F
    points: list
    before: tuple
    after: tuple


def partition(curves, depth_rows, grid, budget):
    require(isinstance(depth_rows,list) and len(depth_rows)==len(curves),"细分段数不符")
    patches = []
    prefix = (F(0),F(0))
    for seg,(curve,row) in enumerate(zip(curves,depth_rows),1):
        require(isinstance(row,list) and 1<=len(row)<=budget-len(patches),"细分叶数超出预算")
        a = F(0)
        for depth in row:
            require(type(depth) is int and 0<=depth<=2048,"细分深度超界")
            width = F(1,2**depth)
            b = a+width
            require((a/width).denominator==1 and b<=1,"非对齐二进制子区间")
            p = curve_patch(curve,a,b)
            lower = edge(p[0],p[-1],grid,False)
            upper = sum(edge(x,y,grid,True) for x,y in zip(p,p[1:]))
            after = (prefix[0]+lower,prefix[1]+upper)
            patches.append(Patch(seg,a,b,p,prefix,after))
            prefix = after
            a = b
        require(a==1,f"第 {seg} 段有未覆盖的区间")
    return patches


def expected_station(distance, patches, tolerance):
    total = patches[-1].after
    row = {"distance":distance}
    if distance < 0 or distance > total[1]:
        return dict(row,status="out_of_range")
    intervals = {}
    coords = []
    first = None
    for p in patches:
        if p.before[0] > distance:
            break
        if p.after[1] < distance:
            continue
        a,b = p.a,p.b
        hull = p.points
        prefix = p.before
        moving = any(pt!=hull[0] for pt in hull[1:])
        if moving and p.before[0]==distance:
            b = a
            hull = [hull[0]]
        elif moving and p.after[1]==distance:
            a = b
            hull = [hull[-1]]
            prefix = p.after
        bounds = intervals.setdefault(p.seg,[a,b])
        bounds[1] = b
        coords.extend(hull)
        if first is None:
            first = dict(segment=p.seg,t=a,point=hull[0],prefix=prefix,
                         residual_upper=max(abs(v-distance) for v in prefix))
    x,y = zip(*coords)
    box = (min(x),min(y),max(x),max(y))
    diameter = max(x)-min(x)+max(y)-min(y)
    if distance>total[0]:
        status = "existence_unresolved"
    elif max(diameter,first["residual_upper"])<=tolerance:
        status = "certified"
    else:
        status = "coarse"
    return dict(row,status=status,parameters=[dict(segment=s,t=ab) for s,ab in intervals.items()],
                bbox=box,diameter_upper=diameter,witness=first)


def compare(expected,actual,field):
    if isinstance(expected,F):
        require(type(actual) is str and str(expected)==actual,f"{field} 数值不符")
    elif isinstance(expected,dict):
        require(type(actual) is dict and expected.keys()==actual.keys(),f"{field} 字段不符")
        for key,v in expected.items():
            compare(v,actual[key],f"{field}.{key}")
    elif isinstance(expected,(tuple,list)):
        require(type(actual) is list and len(expected)==len(actual),f"{field} 数量不符")
        for i,v in enumerate(expected):
            compare(v,actual[i],f"{field}[{i}]")
    else:
        require(type(expected) is type(actual) and expected==actual,f"{field} 不符")


def audit(raw,report,proof):
    require(type(proof) is dict and set(proof)=={"format","source_sha256","base_depths","final_depths"},"细分证明格式错误")
    require(proof["format"]=="cord-partition/1","版本错误")
    require(proof["source_sha256"]==hashlib.sha256(raw).hexdigest(),"源文件 SHA-256 不符")
    data = decode(raw)
    require(type(data) is dict and type(report) is dict,"输入或回执格式错误")
    unit,paths,stations = data["unit"],data["segments"],data["stations"]
    require(type(unit) is str and 1<=len(unit.strip())<=24 and unit.isprintable(),"单位错误")
    require(type(paths) is list and 1<=len(paths)<=256 and type(stations) is list and 1<=len(stations)<=256,"输入数量错误")
    curves = []
    for path in paths:
        require(type(path) is list and len(path)==4 and all(type(p) is list and len(p)==2 for p in path),"控制点格式错误")
        curve = [tuple(map(source_number,p)) for p in path]
        require(not curves or curves[-1][-1]==curve[0],"源路径不连续")
        curves.append(curve)
    tol = source_number(data["tolerance"])
    budget = report.get("budget")
    require(tol>0 and type(budget) is int and len(curves)<=budget<=65536,"容差或预算错误")
    grid = 10**12*budget*max(1,-(-1//tol))
    base = partition(curves,proof["base_depths"],grid,budget)
    final = partition(curves,proof["final_depths"],grid,budget)
    base_edges = {(p.seg,p.b) for p in base}
    require(base_edges.issubset({(p.seg,p.b) for p in final}),"最终划分丢失初始边界")
    require(len(base)==budget or base[-1].after[1]-base[-1].after[0]<=tol/8,"初始划分未达到误差预算")
    low,high = final[-1].after
    result = dict(unit=unit,tolerance=tol,total=[low,high],total_width=high-low,total_certified=high-low<=tol,
                  budget=budget,base_leaves=len(base),leaves=len(final),budget_reached=len(final)==budget,
                  stations=[expected_station(source_number(x),final,tol) for x in stations])
    compare(result,report,"receipt")
    return {"verified":True,"leaves":len(final),"stations":len(stations)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field,text in [("source","原路径"),("receipt","JSON 回执"),("proof","细分证明")]:
        parser.add_argument(field,type=Path,help=text)
    args = parser.parse_args()
    try:
        result = audit(args.source.read_bytes(),decode(args.receipt.read_bytes()),decode(args.proof.read_bytes()))
    except (OSError,ValueError,KeyError,ZeroDivisionError,RecursionError) as exc:
        parser.exit(2,f"核验失败：{exc}\n")
    print(json.dumps(result))

if __name__=="__main__":
    main()
