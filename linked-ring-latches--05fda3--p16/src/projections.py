"""Reverse BFS on a pair of retained rows. Drop guards on omitted rows before evaluating a lever."""
from collections import deque
from itertools import combinations

def tables(board,capacity):
    """Reserve each pair's whole Cartesian domain so a partial table is never used."""
    if type(capacity) is not int or not 0<=capacity<=200000:
        raise ValueError("pair-budget 必须在 0–200000 之间")
    out=[]
    remaining=capacity
    pairs=sorted(combinations(range(len(board.widths)),2),
                 key=lambda p:(sum(board.widths[i] for i in p),p))
    for pair in pairs:
        size=1<<sum(board.widths[i] for i in pair)
        if size>remaining:
            continue
        remaining-=size
        # Several full levers can collapse to one abstract move.
        wires=set()
        for ends in board.rods.values():
            kept=tuple((pair.index(i),mask,req,flip) for i,mask,req,flip in ends if i in pair)
            if kept: wires.add(kept)
        target=tuple(board.goal[i] for i in pair)
        todo=deque([target]); distance={target:0}
        while todo:
            s=todo.popleft()
            for wire in wires:
                if any((s[i]&mask)!=req for i,mask,req,_ in wire):
                    continue
                after=list(s)
                for i,_,_,flip in wire:
                    after[i]^=flip
                n=tuple(after)
                if n not in distance:
                    distance[n]=distance[s]+1
                    todo.append(n)
        out.append((pair,distance))
    return out
