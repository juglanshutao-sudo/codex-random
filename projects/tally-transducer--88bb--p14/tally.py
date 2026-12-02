"""Exact tropical decoding for one input string. All offsets count Unicode code points."""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
import heapq
import json
from pathlib import Path
import re
import sys

SCALE = 10**9
NUMBER = re.compile(r"(0|[1-9][0-9]{0,17})(?:\.([0-9]{1,9}))?\Z")
MAX_WORD = 8192
MAX_ARCS = 20000
MAX_NODES = 50000
MAX_EDGES = 100000
MAX_CHECKS = 2000000
MAX_PREFIXES = 250000
SINK = ("", -1, -1)


class ModelError(ValueError):
    """The transducer, input, or search budget is invalid for this decoder."""


def amount(value):
    if type(value) not in (str, int, DecimalLiteral):
        raise ModelError("cost requires a nonnegative decimal integer or decimal literal")
    match = NUMBER.fullmatch(str(value))
    if not match:
        raise ModelError("cost requires 1–18 integer digits and optionally 1–9 decimal places")
    return int(match[1])*SCALE + int((match[2] or "").ljust(9,"0"))


def display(value):
    whole, decimals = divmod(value,SCALE)
    return str(whole) if not decimals else f"{whole}.{decimals:09d}".rstrip("0")


def label(value, context, *, empty=False):
    if type(value) is not str or len(value)>128 or (not empty and not value):
        raise ModelError(f"{context} requires a string of {'0' if empty else '1'}–128 code points")
    return value


@dataclass(frozen=True, slots=True)
class Arc:
    id: str
    src: str
    dst: str
    read: str
    write: str
    cost: int


@dataclass(frozen=True, slots=True)
class Edge:
    src: tuple
    dst: tuple
    arc: Arc | None
    cost: int

    @property
    def write(self):
        return self.arc.write if self.arc else ""


def parse(model):
    if not isinstance(model,dict) or set(model)!={"start","final","arcs"}:
        raise ModelError("model requires exactly start, final and arcs")
    start=label(model["start"],"start")
    if not isinstance(model["final"],dict) or not isinstance(model["arcs"],list):
        raise ModelError("final must be an object and arcs an array")
    if len(model["arcs"])>MAX_ARCS or len(model["final"])>MAX_NODES:
        raise ModelError("model exceeds arc or final-state budget")
    finals={label(k,"final state"):amount(v) for k,v in model["final"].items()}
    by_source=defaultdict(list)
    ids=set()
    for i,row in enumerate(model["arcs"]):
        if not isinstance(row,dict) or set(row)!={"id","src","dst","read","write","cost"}:
            raise ModelError(f"arc {i} requires id, src, dst, read, write, cost")
        arc=Arc(*(label(row[k],f"arc {i} {k}",empty=k in ("read","write"))
                  for k in ("id","src","dst","read","write")),amount(row["cost"]))
        if arc.id in ids:
            raise ModelError(f"duplicate arc id {arc.id!r}")
        ids.add(arc.id)
        by_source[arc.src,arc.read[:1]].append(arc)
    return start,finals,by_source


def product(start,finals,by_source,word,target=None):
    origin=(start,0,0 if target is not None else -1)
    seen={origin}
    queue=deque([origin])
    forward=defaultdict(list)
    reverse=defaultdict(list)
    checks=edges=0
    while queue:
        node=queue.popleft()
        state,pos,out_pos=node
        end_of_target = target is None or out_pos==len(target)
        if pos==len(word) and end_of_target and state in finals:
            edge=Edge(node,SINK,None,finals[state])
            forward[node].append(edge)
            reverse[SINK].append(edge)
            edges+=1
        keys=("",word[pos]) if pos<len(word) else ("",)
        for key in keys:
            for arc in by_source.get((state,key),()):
                checks+=1
                if checks>MAX_CHECKS:
                    raise ModelError("search exceeds arc-match budget")
                if not word.startswith(arc.read,pos):
                    continue
                next_out = -1
                if target is not None:
                    if not target.startswith(arc.write,out_pos):
                        continue
                    next_out=out_pos+len(arc.write)
                dest=(arc.dst,pos+len(arc.read),next_out)
                edge=Edge(node,dest,arc,arc.cost)
                forward[node].append(edge)
                reverse[dest].append(edge)
                edges+=1
                if dest not in seen:
                    seen.add(dest)
                    queue.append(dest)
        if len(seen)>MAX_NODES or edges>MAX_EDGES:
            raise ModelError("reachable product exceeds node or edge budget")
    return origin,forward,reverse


def distances(reverse):
    """Reverse Dijkstra includes each final cost through a virtual sink edge."""
    dist={SINK:0}
    heap=[(0,SINK)]
    while heap:
        cost,dst=heapq.heappop(heap)
        if dist[dst]!=cost:
            continue
        for edge in reverse.get(dst,()):
            total=cost+edge.cost
            if edge.src not in dist or total<dist[edge.src]:
                dist[edge.src]=total
                heapq.heappush(heap,(total,edge.src))
    return dist


def optimal_graph(origin,forward,dist):
    queue=deque([origin])
    parent={origin:None}
    graph=defaultdict(list)
    reverse=defaultdict(list)
    node_order=[]
    while queue:
        node=queue.popleft()
        node_order.append(node)
        for edge in forward.get(node,()):
            if edge.dst not in dist or dist[node]!=edge.cost+dist[edge.dst]:
                continue
            graph[node].append(edge)
            reverse[edge.dst].append(edge)
            if edge.dst not in parent:
                parent[edge.dst]=edge
                queue.append(edge.dst)
    return graph,reverse,parent,node_order


def components(nodes,graph,reverse):
    """Iterative Kosaraju; depths can exceed Python's call stack."""
    visited=set()
    finish=[]
    for seed in nodes:
        if seed in visited:
            continue
        visited.add(seed)
        stack=[(seed,iter(graph[seed]))]
        while stack:
            node,outgoing=stack[-1]
            edge=next(outgoing,None)
            if edge is None:
                finish.append(node)
                stack.pop()
            elif edge.dst not in visited:
                visited.add(edge.dst)
                stack.append((edge.dst,iter(graph[edge.dst])))
    groups={}
    for seed in reversed(finish):
        if seed in groups:
            continue
        groups[seed]=seed
        queue=[seed]
        while queue:
            node=queue.pop()
            for edge in reverse[node]:
                if edge.src not in groups:
                    groups[edge.src]=seed
                    queue.append(edge.src)
    return groups


def backtrack(node,parent):
    edges=[]
    while parent[node] is not None:
        edge=parent[node]
        edges.append(edge)
        node=edge.src
    return edges[::-1]


def onward(start,reverse):
    """One acyclic route to the sink from every tight vertex."""
    following={SINK:None}
    queue=deque([SINK])
    while queue:
        node=queue.popleft()
        for edge in reverse[node]:
            if edge.src not in following:
                following[edge.src]=edge
                queue.append(edge.src)
    edges=[]
    while start!=SINK:
        edge=following[start]
        edges.append(edge)
        start=edge.dst
    return edges


def return_route(edge,graph,groups):
    """Close an internal SCC edge into a concrete cycle with a BFS return route."""
    parent={edge.dst:None}
    queue=deque([edge.dst])
    while edge.src not in parent:
        node=queue.popleft()
        for other in graph[node]:
            if groups[other.dst]==groups[node] and other.dst not in parent:
                parent[other.dst]=other
                queue.append(other.dst)
    return [edge]+backtrack(edge.src,parent)


def different_prefix(nodes,graph,parent):
    """Intern (prior prefix, code point); identical strings have identical handles."""
    prefixes={nodes[0]:0}
    trie={}
    for node in nodes:
        for edge in graph[node]:
            handle=prefixes[node]
            for char in edge.write:
                key=(handle,char)
                dest=trie.get(key)
                if dest is None:
                    if len(trie)>=MAX_PREFIXES:
                        raise ModelError("output comparison exceeds prefix budget")
                    dest=trie[key]=len(trie)+1
                handle=dest
            if edge is parent[edge.dst]:
                prefixes[edge.dst]=handle
            elif prefixes[edge.dst]!=handle:
                return edge
    return None


def trace(edges):
    terminal=edges[-1]
    steps=[]
    output=[]
    cost=0
    out_pos=0
    for edge in edges[:-1]:
        arc=edge.arc
        cost+=arc.cost
        output.append(arc.write)
        steps.append({"id":arc.id,"src":arc.src,"dst":arc.dst,
                      "read":arc.read,"write":arc.write,"span":[edge.src[1],edge.dst[1]],
                      "output_span":[out_pos,out_pos+len(arc.write)],
                      "cost":display(arc.cost),"running_cost":display(cost)})
        out_pos+=len(arc.write)
    return {"output":"".join(output),"cost":display(cost+terminal.cost),
            "final_state":terminal.src[0],"final_cost":display(terminal.cost),"steps":steps}


def witness_pair(best,first,second,require_output):
    """At least one candidate differs from the chosen best in the required way."""
    for candidate in (first,second):
        record=trace(candidate)
        if require_output:
            if record["output"]!=best["output"]:
                return record
        elif record["steps"]!=best["steps"]:
            return record
    raise AssertionError("witness construction did not distinguish the paths")


def cheapest(parsed,word):
    origin,_,reverse=product(*parsed,word)
    return distances(reverse).get(origin)


def decode(model,word,*,target=None):
    if not isinstance(word,str) or len(word)>MAX_WORD:
        raise ModelError(f"input requires at most {MAX_WORD} Unicode code points")
    if target is not None and (not isinstance(target,str) or len(target)>MAX_WORD):
        raise ModelError(f"target requires at most {MAX_WORD} Unicode code points")
    parsed=parse(model)
    if target is None:
        return analyze(parsed,word,None)
    # Search each tape setting independently; retaining both products doubles peak memory.
    baseline=cheapest(parsed,word)
    result=analyze(parsed,word,target) if baseline is not None else {"status":"no_match","input":word}
    result["target"]=target
    result["unconstrained_cost"]=None if baseline is None else display(baseline)
    result["extra_cost"]=None
    if result["status"]=="match":
        # An accumulated optimum may have more than 18 integer digits.
        whole,_,fraction=result["cost"].partition(".")
        cost=int(whole)*SCALE+int(fraction.ljust(9,"0"))
        result["extra_cost"]=display(cost-baseline)
    return result


def analyze(parsed,word,target):
    origin,forward,backward=product(*parsed,word,target)
    dist=distances(backward)
    if origin not in dist:
        return {"status":"no_match","input":word}
    graph,reverse,parent,nodes=optimal_graph(origin,forward,dist)
    best=trace(backtrack(SINK,parent))
    result={"status":"match","input":word,"cost":best["cost"],"paths":"one","outputs":"one",
            "best":best,"alternative":None,"pump":None}
    extra=next((e for n in nodes for e in graph[n] if e is not parent[e.dst]),None)
    if extra is None:
        return result
    groups=components(nodes,graph,reverse)
    cycle=None
    for node in nodes:
        for edge in graph[node]:
            if groups[node]==groups[edge.dst]:
                if cycle is None or edge.write:
                    cycle=edge
                if edge.write:
                    break
        if cycle is not None and cycle.write:
            break
    result["paths"]="infinite" if cycle is not None else "multiple"
    if cycle is not None:
        prefix=backtrack(cycle.src,parent)
        loop=return_route(cycle,graph,groups)
        suffix=onward(cycle.src,reverse)
        result["pump"]={"prefix":[e.arc.id for e in prefix],"cycle":[e.arc.id for e in loop],
                        "suffix":[e.arc.id for e in suffix[:-1]],"final_state":suffix[-1].src[0],
                        "cycle_output":"".join(e.write for e in loop)}
    if cycle is not None and cycle.write:
        result["outputs"]="infinite"
        result["alternative"]=witness_pair(best,prefix+suffix,prefix+loop+suffix,True)
    else:
        difference=different_prefix(nodes,graph,parent) if target is None else None
        edge=difference or extra
        suffix=onward(edge.dst,reverse)
        first=backtrack(edge.dst,parent)+suffix
        second=backtrack(edge.src,parent)+[edge]+suffix
        if difference:
            result["outputs"]="multiple"
        result["alternative"]=witness_pair(best,first,second,difference is not None)
    return result


class DecimalLiteral(str):
    """Unquoted decimal JSON literal; keep exact spelling and distinguish from labels."""


def unique_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ModelError(f"duplicate JSON key {key!r}")
        obj[key]=value
    return obj


def read_model(path):
    with Path(path).open("rb") as f:
        data=f.read(8_000_001)
    if len(data)>8_000_000:
        raise ModelError("model JSON exceeds 8 MB")
    return json.loads(data.decode("utf-8"),parse_float=DecimalLiteral,
                      object_pairs_hook=unique_object)


def readable(result):
    target_line=[]
    if "target" in result:
        baseline=result["unconstrained_cost"]
        delta=result["extra_cost"]
        target_line=[f"Target {json.dumps(result['target'])}   Unconstrained cost {baseline if baseline is not None else 'unreachable'}"
                     f"   Extra cost {delta if delta is not None else 'unreachable'}"]
    if result["status"]=="no_match":
        return "\n".join(target_line+["No accepting path for "+json.dumps(result["input"])])
    lines=target_line+[f"Minimum cost {result['cost']}   Optimal paths {result['paths']}   Distinct outputs {result['outputs']}"]
    for field in ("best","alternative"):
        record=result[field]
        if record is None:
            continue
        lines.append(f"\n{field.capitalize()}  {json.dumps(record['output'])}")
        for s in record["steps"]:
            a,b=s["span"]
            lines.append(f"  [{a},{b}) {json.dumps(s['id'])}  {json.dumps(s['src'])} -> {json.dumps(s['dst'])}"
                         f"  {json.dumps(s['read'])} / {json.dumps(s['write'])}  +{s['cost']} = {s['running_cost']}")
        lines.append(f"  Final {json.dumps(record['final_state'])}  +{record['final_cost']} = {record['cost']}")
    if result["pump"]:
        lines.append("\nRepeatable optimum: "+json.dumps(result["pump"],sort_keys=True))
    return "\n".join(lines)


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model",help="UTF-8 JSON transducer")
    cli.add_argument("word",help="literal input string; use '' for empty")
    cli.add_argument("--target",help="pin the output string and measure its cost premium")
    cli.add_argument("--json",action="store_true",help="emit traces and diagnostics as JSON")
    args=cli.parse_args(argv)
    try:
        result=decode(read_model(args.model),args.word,target=args.target)
    except (OSError,ValueError,RecursionError) as exc:
        cli.exit(2,f"tally: {exc}\n")
    print(json.dumps(result,indent=2) if args.json else readable(result))
    return 0 if result["status"]=="match" else 1


if __name__=="__main__":
    sys.exit(main())
