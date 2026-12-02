"""All 3x3 rectangle tilings: independent bottom-up cost vs top-down search."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import block
from planner import minimum_depth, solve, tree_depth
from replay import verify


def rect(x,y,X,Y):
    return [[x,y],[X,y],[X,Y],[x,Y]]


def tilings(done=0, parts=()):
    if done==511:
        yield parts
        return
    pos=next(i for i in range(9) if not done & (1<<i))
    x,y=pos%3,pos//3
    for X in range(x+1,4):
        for Y in range(y+1,4):
            bits=sum(1<<(3*b+a) for a in range(x,X) for b in range(y,Y))
            if not bits & done:
                yield from tilings(bits|done, parts+((x,y,X,Y),))


def optimal(boxes):
    # A rectangle can be formed only from two already achievable rectangles
    # whose joint bounding box area equals their summed area. Enumerate subsets
    # and all unordered child pairs. Infinity represents an unreachable shape.
    @lru_cache(None)
    def depth(ids):
        if len(ids)==1:
            return 0
        subset=[boxes[i] for i in ids]
        x,y,X,Y=zip(*subset)
        if (max(X)-min(x))*(max(Y)-min(y))!=sum((X-x)*(Y-y) for x,y,X,Y in subset):
            return float('inf')
        scores=[]
        for k in range(len(ids)-1):
            for extra in combinations(ids[1:],k):
                a=(ids[0],)+extra
                b=tuple(i for i in ids if i not in a)
                scores.append(1+max(depth(a),depth(b)))
        return min(scores)
    return depth(tuple(range(len(boxes))))


if __name__=='__main__':
    hit=blocked=improved=above=0
    for boxes in tilings():
        o,p=block({'boundary':rect(0,0,3,3),
                   'pieces':{f'P{i}':rect(*b) for i,b in enumerate(boxes)}})
        cert=minimum_depth(o,p)
        verify(o,p,cert)
        actual=tree_depth(cert['tree']) if cert['kind']=='slicing' else float('inf')
        assert actual==optimal(boxes)
        hit+=1
        if actual==float('inf'):
            blocked+=1
        else:
            improved+=actual<tree_depth(solve(o,p)['tree'])
            above+=actual>(len(boxes)-1).bit_length()
    print(f'{hit} tilings checked; {blocked} blocked; {improved} shorter than first; {above} above leaf-count bound')
