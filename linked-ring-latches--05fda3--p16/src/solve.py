"""Certified shortest paths on coupled rows of Chinese rings. Standard library only."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from heapq import heappop, heappush
import json
import os
import tempfile
from pathlib import Path

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复 JSON 键 {key}")
        result[key] = value
    return result

def load(path):
    return json.loads(Path(path).read_text(), object_pairs_hook=unique)

def fingerprint(data):
    return sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def rank(gray):
    binary = 0
    while gray:
        binary ^= gray
        gray >>= 1
    return binary

@dataclass
class Board:
    data: dict
    widths: tuple
    start: tuple
    goal: tuple
    rods: dict

    @classmethod
    def parse(cls, data):
        if not isinstance(data,dict) or set(data) != {"title","rows","latches","start","goal"}:
            raise ValueError("需要 title、rows、latches、start、goal 五个字段")
        if not isinstance(data["title"],str) or not data["title"].strip():
            raise ValueError("title 需要非空题名")
        widths = data["rows"]
        if not isinstance(widths,list) or not 1<=len(widths)<=6 or any(type(w) is not int or not 1<=w<=12 for w in widths) or sum(widths)>30:
            raise ValueError("rows 需要 1–6 排，每排 1–12 环，总计不超过 30")
        def state(field):
            bits = data[field]
            if not isinstance(bits,list) or len(bits)!=len(widths) or any(
                not isinstance(b,str) or len(b)!=w or set(b)-set("01") for b,w in zip(bits,widths)):
                raise ValueError(f"{field} 各排须为等宽的二进制字符串")
            return tuple(int(b,2) for b in bits)
        start, goal = state("start"), state("goal")
        rods = data["latches"]
        if not isinstance(rods,dict) or not 1<=len(rods)<=32:
            raise ValueError("latches 需要 1–32 根具名拉杆")
        compiled = {}
        for name, ends in rods.items():
            if not isinstance(name,str) or not name.strip() or len(name)>48:
                raise ValueError("拉杆名称无效")
            if not isinstance(ends,list) or len(ends)!=len(widths) or any(
                type(k) is not int or not 0<=k<=w for k,w in zip(ends,widths)) or not any(ends):
                raise ValueError(f"{name} 需要每排一项且至少一端接线，各环号须在排内")
            # row, lower-bit mask, required lower bits, toggled bit
            compiled[name] = tuple((i,(1<<(k-1))-1,(1<<(k-2)) if k>1 else 0,1<<(k-1))
                                   for i,k in enumerate(ends) if k)
        return cls(data,tuple(widths),start,goal,compiled)

    def neighbors(self,state):
        for name,ends in self.rods.items():
            if all((state[i] & mask)==required for i,mask,required,_ in ends):
                after=list(state)
                for i,_,_,flip in ends:
                    after[i] ^= flip
                yield name,tuple(after)

    def label(self,state):
        return ":".join(f"{v:0{w}b}" for v,w in zip(state,self.widths))

def search(board,limit,heuristic="rank",pair_budget=8192,total_limit=None):
    if type(limit) is not int or not 0<=limit<=200000:
        raise ValueError("limit 必须为 0–200000 的整数")
    if heuristic not in {"rank","pairs"}:
        raise ValueError("未知下界")
    if total_limit is not None and (type(total_limit) is not int or not 0<=total_limit<=400000):
        raise ValueError("total-limit 必须在 0–400000 之间")
    target = tuple(map(rank,board.goal))
    def rank_bound(s):
        return max(abs(rank(v)-r) for v,r in zip(s,target))
    result={"format":"rings-v1","board_sha256":fingerprint(board.data)}
    bound=rank_bound
    abstract_work=0
    if heuristic=="pairs":
        from projections import tables
        limit_for_tables=pair_budget if total_limit is None else min(pair_budget,total_limit)
        if type(pair_budget) is not int or not 0<=pair_budget<=200000:
            raise ValueError("pair-budget 必须在 0–200000 之间")
        db=tables(board,limit_for_tables)
        abstract_work=sum(len(d) for _,d in db)
        result["abstract_expanded"]=abstract_work
        result["rank_start_bound"]=rank_bound(board.start)
        result["pair_rows"]=[list(pair) for pair,_ in db]
        if db:
            result["format"]="rings-pairs-v1"
        for pair,table in db:
            if tuple(board.start[i] for i in pair) not in table:
                closure=[":".join(f"{v:0{board.widths[i]}b}" for i,v in zip(pair,s)) for s in sorted(table)]
                return {**result,"status":"unreachable","expanded":0,
                        "projected_rows":list(pair),"goal_closure":closure}
        def pair_bound(s):
            return max([rank_bound(s)]+[table[s[pair[0]],s[pair[1]]] for pair,table in db])
        bound=pair_bound
        result["start_bound"]=bound(board.start)
    if total_limit is not None:
        limit=min(limit,total_limit-abstract_work)
    queue=[(bound(board.start),0,board.start)]
    distance={board.start:0}
    parents={}
    expanded={}
    while queue:
        f, neg_g, state=heappop(queue)
        g=-neg_g
        if g!=distance[state] or state in expanded:
            continue
        if state==board.goal:
            steps=[]
            current=state
            while current!=board.start:
                prev,rod=parents[current]
                steps.append({"rod":rod,"after":board.label(current)})
                current=prev
            # All states that could still lie on a strictly shorter walk are closed.
            cut={board.label(s):depth for s,depth in expanded.items() if depth+bound(s)<g}
            return {**result,"status":"shortest","expanded":len(expanded),"distance":g,
                    "steps":steps[::-1],"lower_cut":cut}
        if len(expanded)==limit:
            return {**result,"status":"budget","expanded":len(expanded),"frontier_lower_bound":f}
        expanded[state]=g
        for rod,neighbor in board.neighbors(state):
            if g+1<distance.get(neighbor, float("inf")):
                distance[neighbor]=g+1
                parents[neighbor]=(state,rod)
                heappush(queue,(g+1+bound(neighbor),-(g+1),neighbor))
    return {**result,"status":"unreachable","expanded":len(expanded),
            "closure":[board.label(s) for s in sorted(expanded)]}

def write_certificate(path,text):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,
                                         prefix=".rings-",delete=False) as stream:
            temporary=Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary,path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description="共闩九连环 · 求最短杆序或不可达闭包")
    p.add_argument("board",type=Path)
    p.add_argument("--limit",type=int,default=50000,help="最多展开的联合状态数，默认 50000")
    p.add_argument("--heuristic",choices=("rank","pairs"),default="rank",help="单排格雷秩或双排抽象距离下界")
    p.add_argument("--pair-budget",type=int,default=8192,help="所有选用双排的笛卡尔域容量之和的上限")
    p.add_argument("--total-limit",type=int,help="抽象展开与联合展开之和的硬上限")
    p.add_argument("--out",type=Path,help="证书或未决报告；默认打印 JSON")
    args=p.parse_args()
    try:
        if args.out and args.out.exists() and args.out.samefile(args.board):
            raise ValueError("输出与输入题板是同一文件")
        result=search(Board.parse(load(args.board)),args.limit,args.heuristic,args.pair_budget,args.total_limit)
        output=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if args.out:
            write_certificate(args.out,output)
            print(f"{result['status']}  expanded={result['expanded']}  {args.out}")
        else:
            print(output,end="")
        if result["status"]=="budget":
            p.exit(3)
    except (OSError,ValueError) as exc:
        p.exit(2,f"题板错误：{exc}\n")

if __name__=="__main__":
    main()
