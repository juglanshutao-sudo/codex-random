"""Standalone certificate verifier. No imports from the solver; literal Gray chains define all legal rod ends."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path

def require(test,reason):
    if not test:
        raise ValueError(reason)

def read_file(path):
    def distinct(pairs):
        d=dict(pairs)
        require(len(d)==len(pairs),"JSON 键重复")
        return d
    return json.loads(Path(path).read_text(),object_pairs_hook=distinct)

def verify(board,cert):
    require(isinstance(board,dict) and set(board)=={"title","rows","latches","start","goal"},"题板字段错误")
    require(isinstance(board["title"],str) and board["title"].strip(),"题名无效")
    widths=board["rows"]
    require(isinstance(widths,list) and 1<=len(widths)<=6 and
            all(type(n) is int and 1<=n<=12 for n in widths) and sum(widths)<=30,"排宽无效")
    # Generate Gray-code strings, using the reflection construction rather than an inverse-rank routine.
    positions=[]
    for w in widths:
        chain=[""]
        for _ in range(w):
            chain=["0"+s for s in chain]+["1"+s for s in reversed(chain)]
        positions.append({s:i for i,s in enumerate(chain)})
    def bits(value):
        require(isinstance(value,str),"状态须为位串")
        rows=value.split(":")
        require(len(rows)==len(widths) and all(row in order for row,order in zip(rows,positions)),
                f"状态位宽或字符错误：{value}")
        return rows
    def endpoint(field):
        v=board[field]
        require(isinstance(v,list) and len(v)==len(widths) and all(isinstance(x,str) and x in p for x,p in zip(v,positions)),f"{field} 格式错误")
        return ":".join(v)
    start,goal=endpoint("start"),endpoint("goal")
    rods=board["latches"]
    require(isinstance(rods,dict) and 1<=len(rods)<=32,"拉杆数错误")
    for rod,ends in rods.items():
        require(isinstance(rod,str) and rod.strip() and len(rod)<=48 and isinstance(ends,list) and len(ends)==len(widths)
                and all(type(k) is int and 0<=k<=w for k,w in zip(ends,widths)) and any(ends),"接线错误")
    def projected_step(rows,rod,indices):
        after=[]
        for row,i in zip(rows,indices):
            k,order=rods[rod][i],positions[i]
            if k:
                j=len(row)-k
                new=row[:j]+("1" if row[j]=="0" else "0")+row[j+1:]
                if abs(order[row]-order[new])!=1:
                    return None
                after.append(new)
            else:
                after.append(row)
        return tuple(after)
    def step(state,rod):
        nxt=projected_step(bits(state),rod,range(len(widths)))
        return ":".join(nxt) if nxt is not None else None
    goal_rank=[p[r] for p,r in zip(positions,bits(goal))]
    abstract=[]
    def h(state):
        rows=bits(state)
        base=max(abs(p[r]-g) for r,p,g in zip(rows,positions,goal_rank))
        for (i,j),table in abstract:
            key=(rows[i],rows[j])
            require(key in table,"下界状态落在目标投影分量外")
            base=max(base,table[key])
        return base
    require(isinstance(cert,dict) and cert.get("format") in ("rings-v1","rings-pairs-v1"),"证书格式错误")
    digest=hashlib.sha256(json.dumps(board,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    require(cert.get("board_sha256")==digest,"证书与题板摘要不符")
    status=cert.get("status")
    if cert["format"]=="rings-pairs-v1":
        pairs=cert.get("pair_rows")
        require(isinstance(pairs,list) and len(pairs)>0,"缺少投影排号")
        used=set()
        for pair in pairs:
            require(isinstance(pair,list) and len(pair)==2 and all(type(i) is int for i in pair)
                    and 0<=pair[0]<pair[1]<len(widths) and tuple(pair) not in used,"无效或重复投影排号")
            used.add(tuple(pair))
        require(sum(1<<(widths[i]+widths[j]) for i,j in used)<=200000,"投影域容量超过格式上限")
        if "projected_rows" in cert:
            pair=cert["projected_rows"]
            require(status=="unreachable" and isinstance(pair,list) and all(type(i) is int for i in pair)
                    and pair in pairs,"无效的投影不可达声明")
            raw=cert.get("goal_closure")
            require(isinstance(raw,list) and all(isinstance(s,str) for s in raw),"缺少投影目标闭包")
            closure={tuple(s.split(":")) for s in raw}
            g=tuple(board["goal"][i] for i in pair); origin=tuple(board["start"][i] for i in pair)
            require(len(raw)==len(closure) and g in closure and origin not in closure,"目标投影闭包端点错误")
            for s in closure:
                require(len(s)==2 and all(r in positions[i] for r,i in zip(s,pair)),"投影位宽错误")
                for rod in rods:
                    nxt=projected_step(s,rod,pair)
                    require(nxt is None or nxt in closure,f"投影闭包漏边 {s} --{rod}--> {nxt}")
            return f"不可达已证 · 双排 {pair} 目标闭包 {len(closure)} 个状态"
        if status=="shortest":
            for pair in pairs:
                goal_pair=tuple(board["goal"][i] for i in pair)
                dist={goal_pair:0}; todo=deque([goal_pair])
                while todo:
                    cur=todo.popleft()
                    for rod in rods:
                        nxt=projected_step(cur,rod,pair)
                        if nxt is not None and nxt not in dist:
                            dist[nxt]=dist[cur]+1
                            todo.append(nxt)
                abstract.append((pair,dist))
    if status=="unreachable":
        raw=cert.get("closure")
        require(isinstance(raw,list) and all(isinstance(s,str) for s in raw),"缺少闭包")
        closure=set(raw)
        require(len(closure)==len(raw) and start in closure and goal not in closure,"闭包须含起点、排除目标且无重复")
        for s in sorted(closure):
            bits(s)
            for rod in rods:
                n=step(s,rod)
                require(n is None or n in closure,f"闭包漏边 {s} --{rod}--> {n}")
        return f"不可达已证 · 核验封闭状态 {len(closure)} 个"
    require(status=="shortest","没有可核验的数学结论")
    distance=cert.get("distance")
    steps=cert.get("steps")
    require(type(distance) is int and distance>=0 and isinstance(steps,list) and len(steps)==distance,"杆序长度错误")
    state=start
    for i,entry in enumerate(steps,1):
        require(isinstance(entry,dict) and isinstance(entry.get("rod"),str) and entry["rod"] in rods,"未知拉杆")
        nxt=step(state,entry["rod"])
        require(nxt is not None and nxt==entry.get("after"),f"第 {i} 拉非合法原子动作")
        state=nxt
    require(state==goal,"杆序未抵达目标")
    cut=cert.get("lower_cut")
    require(isinstance(cut,dict) and goal not in cut,"下界证书错误")
    if h(start)<distance:
        require(cut.get(start)==0,"下界区缺起点")
    for s,d in cut.items():
        require(type(d) is int and d>=0 and d+h(s)<distance,"下界区深度或状态错误")
        for rod in rods:
            n=step(s,rod)
            if n is not None and d+1+h(n)<distance:
                require(n in cut and type(cut[n]) is int and cut[n]<=d+1,f"下界区漏边 {s} --{rod}--> {n}")
    return f"最短 {distance} 拉已证 · 合法走步 {len(steps)}，下界区 {len(cut)} 个状态"

def main():
    p=argparse.ArgumentParser(description="独立舍弃求解器的关卡守卫，用反射格雷链验路径与证书")
    p.add_argument("board",type=Path)
    p.add_argument("certificate",type=Path)
    args=p.parse_args()
    try:
        print(verify(read_file(args.board),read_file(args.certificate)))
    except (OSError,ValueError) as exc:
        p.exit(2,f"拒绝：{exc}\n")

if __name__=="__main__":
    main()
