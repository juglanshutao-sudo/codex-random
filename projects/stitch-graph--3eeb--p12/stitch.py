"""Compile a coloured line drawing in millimetres into a running-stitch work order."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import networkx as nx
from route import open_postman, orient_sequence
from dst import encode as encode_dst
from preview import render


def grid(value, label):
    if type(value) not in (int, float) or abs(value) > 2000 or not math.isfinite(value):
        raise ValueError(f'{label} must be a finite number within 2000 mm')
    scaled = value * 10
    if abs(scaled - round(scaled)) > 1e-8:
        raise ValueError(f'{label} must be on the 0.1 mm grid')
    return int(round(scaled))


def pair(value, label):
    if not isinstance(value,list) or len(value)!=2:
        raise ValueError(f'{label} must contain two coordinates')
    return tuple(grid(x,label) for x in value)


def label(value, name):
    if not isinstance(value,str) or not value.strip() or len(value)>90 or any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in value):
        raise ValueError(f'{name} must contain 1–90 printable characters')
    return value


def drawing(raw):
    if not isinstance(raw,dict):
        raise ValueError('input must be a JSON object')
    name=label(raw.get('name'),'name')
    hoop=pair(raw.get('hoop_mm'),'hoop_mm')
    if not all(0 < x <= 5000 for x in hoop):
        raise ValueError('hoop_mm dimensions must be within (0,500] mm')
    threads=raw.get('threads')
    if not isinstance(threads,list) or not 1<=len(threads)<=64:
        raise ValueError('provide 1–64 threads in sewing order')
    layers=[]
    total=0
    for t,thread in enumerate(threads,1):
        if not isinstance(thread,dict):
            raise ValueError(f'thread {t} must be an object')
        caption=label(thread.get('name'),f'thread {t} name')
        color=thread.get('hex')
        if not isinstance(color,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',color):
            raise ValueError(f'thread {t} requires a #RRGGBB colour')
        paths=thread.get('paths')
        if not isinstance(paths,list) or not paths:
            raise ValueError(f'thread {t} needs nonempty paths')
        graph=nx.MultiGraph()
        for p,coords in enumerate(paths,1):
            if not isinstance(coords,list) or len(coords)<2:
                raise ValueError(f'thread {t} path {p} needs two or more points')
            points=[pair(pt,f'thread {t} path {p}') for pt in coords]
            for x,y in points:
                if 2*abs(x)>hoop[0] or 2*abs(y)>hoop[1]:
                    raise ValueError(f'point outside centered hoop at thread {t} path {p}')
            for s,(a,b) in enumerate(zip(points,points[1:]),1):
                if a==b:
                    raise ValueError(f'zero-length edge at thread {t} path {p} segment {s}')
                total+=1
                if total>3000:
                    raise ValueError('design exceeds 3000 source segments')
                graph.add_edge(a,b,id=f'{t}.{p}.{s}',weight=round(math.dist(a,b)*100))
        layers.append((caption,color,graph))
    return name,hoop,layers


def subdivide(a,b,limit):
    """Grid points include b. Verify Euclidean step bound after rounding."""
    n=max(1,math.ceil(math.dist(a,b)/limit))
    while True:
        points=[tuple(round(x+(y-x)*i/n) for x,y in zip(a,b)) for i in range(1,n+1)]
        if all(math.dist(x,y)<=limit for x,y in zip([a]+points,points)):
            return points
        n+=1


def compile_plan(raw,max_mm):
    step=grid(max_mm,'max_stitch_mm')
    if not 5<=step<=100:
        raise ValueError('max_stitch_mm must be 0.5–10.0 mm')
    name,hoop,layers=drawing(raw)
    commands=[]
    runs=[]
    threads=[]
    pos=(0,0)
    def emit(op,target,edge='',repeat=False):
        commands.append(dict(op=op,thread=t,run=run,x_mm=target[0]/10,y_mm=target[1]/10,edge=edge,repeat=repeat))
        if len(commands)>250000:
            raise ValueError('design exceeds 250000 planned commands')
    # Establish an order greedily within each explicitly requested colour.
    ordered=[]
    for t,(caption,color,graph) in enumerate(layers,1):
        threads.append(dict(name=caption,hex=color))
        pending=[]
        for nodes in nx.connected_components(graph):
            comp=graph.subgraph(nodes).copy()
            odd=sum(d%2 for _,d in comp.degree)
            if odd>120:
                raise ValueError('one component exceeds 120 odd vertices')
            pending.append((min(nodes),open_postman(comp),odd))
        while pending:
            choices=[]
            for i,(key,trail,_) in enumerate(pending):
                for reverse,endpoint in ((False,trail[0][0]),(True,trail[-1][1])):
                    choices.append((math.dist(pos,endpoint),key,reverse,i))
            _,_,reverse,i=min(choices)
            _,trail,odd=pending.pop(i)
            pos=trail[0][0] if reverse else trail[-1][1]
            ordered.append((t,odd,trail))
    oriented=orient_sequence([item[2] for item in ordered])
    pos=(0,0)
    previous_thread=0
    for (t,odd,_),trail in zip(ordered,oriented):
        run=len(runs)+1
        if t!=previous_thread:
            emit('LOAD' if t==1 else 'COLOR',pos)
            previous_thread=t
        start=trail[0][0]
        jump=math.dist(pos,start)/10
        if pos!=start:
            emit('JUMP',start)
        emit('ANCHOR',start)
        cnt=1
        seen_edges=set()
        for a,b,edge,_,w in trail:
            # Augmentation identifies copies, not which traversal is sewn first.
            repeated=edge in seen_edges
            seen_edges.add(edge)
            pts=subdivide(a,b,step)
            for pt in pts:
                emit('STITCH',pt,edge,repeated)
            cnt+=len(pts)
        pos=trail[-1][1]
        runs.append(dict(run=run,thread=t,odd=odd,segments=sum(not p[3] for p in trail),
                         start_mm=[v/10 for v in start],end_mm=[v/10 for v in pos],
                         required_mm=sum(p[4] for p in trail if not p[3])/1000,
                         repeat_mm=sum(p[4] for p in trail if p[3])/1000,
                         jump_mm=round(jump,3),needle_drops=cnt))
    emit('END',pos)
    return dict(name=name,hoop_mm=[v/10 for v in hoop],max_stitch_mm=step/10,threads=threads,
                runs=runs,commands=commands)


def write_files(plan,out):
    (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    with (out/'needle.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['n',*plan['commands'][0]])
        w.writeheader()
        for i,c in enumerate(plan['commands'],1):
            w.writerow(dict(n=i,**c))
    (out/'pattern.dst').write_bytes(encode_dst(plan))
    (out/'index.html').write_text(render(plan),encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drawing',type=Path)
    parser.add_argument('output',type=Path,help='new job directory')
    parser.add_argument('--max-stitch-mm',type=float,default=2.5)
    args=parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError('output already exists; choose a new job directory')
        raw=json.loads(args.drawing.read_text(encoding='utf-8-sig'))
        plan=compile_plan(raw,args.max_stitch_mm)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=args.output.parent) as tmp:
            staged=Path(tmp)/'job'
            staged.mkdir()
            write_files(plan,staged)
            staged.rename(args.output)
        print(f"{args.output}: {len(plan['runs'])} runs, {len(plan['commands'])} commands")
    except (ValueError,OSError) as exc:
        parser.exit(2,f'error: {exc}\n')


if __name__=='__main__':
    main()
