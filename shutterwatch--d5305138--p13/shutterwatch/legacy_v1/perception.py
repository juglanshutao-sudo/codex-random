"""Geometry and physical sensing. The guard decision layer sees observations only."""
from __future__ import annotations
import heapq
from collections import deque

DIRS={"n":(0,-1),"e":(1,0),"s":(0,1),"w":(-1,0)}
MATERIALS={
    ".":{"name":"stone 石地","loss":2,"step":4},
    ",":{"name":"carpet 地毯","loss":4,"step":1},
    "=":{"name":"metal 金属","loss":1,"step":8},
    ":":{"name":"glass 碎玻璃","loss":2,"step":7},
    "v":{"name":"vent 通风道","loss":4,"step":1},
}

def key(p):return f"{p[0]},{p[1]}"
def add(p,d):return (p[0]+d[0],p[1]+d[1])
def distance(a,b):return abs(a[0]-b[0])+abs(a[1]-b[1])

def tile(grid,p):
    x,y=p
    return grid[y][x] if 0<=y<len(grid) and 0<=x<len(grid[0]) else "#"

def opaque(grid,doors,p):
    return tile(grid,p)=="#" or (key(p) in doors and not doors[key(p)]["open"])

def line_of_sight(grid,doors,origin,target):
    """Supercover ray; blocked touched corners stop it. Opaque targets are visible."""
    x,y=origin;tx,ty=target;dx,dy=tx-x,ty-y
    nx,ny=abs(dx),abs(dy);sx=1 if dx>0 else -1;sy=1 if dy>0 else -1
    ix=iy=0
    while ix<nx or iy<ny:
        lhs,rhs=(1+2*ix)*ny,(1+2*iy)*nx
        if lhs==rhs:
            if opaque(grid,doors,(x+sx,y)) or opaque(grid,doors,(x,y+sy)):return False
            x,y=x+sx,y+sy;ix,iy=ix+1,iy+1
        elif lhs<rhs:x+=sx;ix+=1
        else:y+=sy;iy+=1
        if (x,y)==(tx,ty):return True
        if opaque(grid,doors,(x,y)):return False
    return True

def in_cone(origin,facing,target,radius):
    dx,dy=target[0]-origin[0],target[1]-origin[1]
    if dx==0 and dy==0:return True
    fx,fy=DIRS[facing];dot=dx*fx+dy*fy;cross=dx*fy-dy*fx
    return dx*dx+dy*dy<=radius*radius and dot>0 and abs(cross)<=dot

def sound_field(grid,doors,origin,loudness):
    """Dijkstra remaining energy. Walls block, every entered tile attenuates."""
    origin=tuple(origin);result={origin:loudness} if loudness>0 else {}
    frontier=[(-loudness,origin)] if loudness>0 else []
    while frontier:
        negative,p=heapq.heappop(frontier);energy=-negative
        if energy!=result[p]:continue
        for d in DIRS.values():
            q=add(p,d);t=tile(grid,q)
            if t=="#":continue
            door=doors.get(key(q));loss=MATERIALS[t]["loss"]+(7 if door and not door["open"] else 0)
            remainder=energy-loss
            if remainder>0 and remainder>result.get(q,0):
                result[q]=remainder;heapq.heappush(frontier,(-remainder,q))
    return result

def brightness(grid,doors,lights,circuits,smoke,p,tick):
    if any(distance(p,s["pos"])<=s["radius"] and s["until"]>tick for s in smoke):return 0
    best=0
    for lamp in lights:
        if lamp.get("covered") or not circuits.get(lamp["group"],True):continue
        d=distance(lamp["pos"],p)
        if d<=lamp["radius"] and line_of_sight(grid,doors,lamp["pos"],p):
            best=max(best,2 if d<=lamp["radius"]-2 else 1)
    return best

def smoke_blocks(smoke,origin,target,tick):
    for cloud in smoke:
        if cloud["until"]<=tick:continue
        x0,y0=origin;x1,y1=target;steps=max(abs(x1-x0),abs(y1-y0),1)*2
        for i in range(steps+1):
            p=(round(x0+(x1-x0)*i/steps),round(y0+(y1-y0)*i/steps))
            if distance(p,cloud["pos"])<=cloud["radius"]:return True
    return False

def navigation(grid,doors,target,origin,forbidden=(),guard=False):
    """Geometry-only shortest step. Ordinary closed doors can be opened en route."""
    origin,target=tuple(origin),tuple(target);forbidden={tuple(p) for p in forbidden}
    if origin==target:return None
    todo=deque([origin]);first={origin:None}
    while todo:
        p=todo.popleft()
        for d in DIRS.values():
            q=add(p,d)
            if q in first or q in forbidden or tile(grid,q)=="#":continue
            if guard and tile(grid,q)=="v":continue
            door=doors.get(key(q))
            if door and door.get("locked"):continue
            first[q]=q if p==origin else first[p]
            if q==target:return first[q]
            todo.append(q)
    return None
