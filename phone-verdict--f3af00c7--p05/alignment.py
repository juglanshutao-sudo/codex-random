"""Exact ordered edit alignment plus partners possible on any optimal path."""
from dataclasses import dataclass
from fractions import Fraction
from math import lcm


@dataclass
class Alignment:
    pairs: list
    ref_options: list
    cand_options: list
    edits: int
    time_cost: Fraction
    multiple: bool


def align(ref, cand):
    n, m = len(ref), len(cand)
    width = m + 1
    if (n+1)*width > 4_000_000:
        raise ValueError('超过 400 万个动态规划状态，请同时按话段切分两个输入')
    # All finite decimal positions are lifted to a common integral tick.
    scale = lcm(*(v.denominator for seq in (ref,cand) for x in seq for v in (x.start,x.end)))
    def ticks(seq):
        return [(int(x.start*scale),int(x.end*scale),x.label) for x in seq]
    a, b = ticks(ref), ticks(cand)
    diag, up, left = 1, 2, 4
    masks = bytearray((n+1)*width)
    masks[1:width] = bytes([left])*m
    previous = [(j,0) for j in range(width)]
    for i, (alo,ahi,alabel) in enumerate(a,1):
        row = [(i,0)]
        masks[i*width] = up
        for j,(blo,bhi,blabel) in enumerate(b,1):
            e,t = previous[j-1]
            d = (e+(alabel != blabel), t+abs(alo-blo)+abs(ahi-bhi))
            u = (previous[j][0]+1,previous[j][1])
            l = (row[-1][0]+1,row[-1][1])
            v = min(d,u,l)
            row.append(v)
            masks[i*width+j] = (diag if d==v else 0)|(up if u==v else 0)|(left if l==v else 0)
        previous = row

    # Traverse only globally optimal edges, from terminal to start.
    # An absent partner (None) represents insertion/deletion.
    seen = bytearray(len(masks))
    seen[-1] = 1
    ro = [set() for _ in a]
    co = [set() for _ in b]
    multiple = False
    for pos in range(len(masks)-1,0,-1):
        if not seen[pos]:
            continue
        i,j = divmod(pos,width)
        mask = masks[pos]
        multiple |= mask.bit_count() > 1
        if mask & diag:
            ro[i-1].add(j-1)
            co[j-1].add(i-1)
            seen[pos-width-1] = 1
        if mask & up:
            ro[i-1].add(None)
            seen[pos-width] = 1
        if mask & left:
            co[j-1].add(None)
            seen[pos-1] = 1
    pairs = []
    i,j = n,m
    while i or j:
        mask = masks[i*width+j]
        if mask & diag:
            i,j = i-1,j-1
            pairs.append((i,j))
        elif mask & up:
            i -= 1
            pairs.append((i,None))
        else:
            j -= 1
            pairs.append((None,j))
    edits, cost = previous[-1]
    return Alignment(pairs[::-1],ro,co,edits,Fraction(cost,scale),multiple)
