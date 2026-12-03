"""Independent 2-D line enumeration and connectivity oracle; also used for V0."""
import json
from itertools import combinations

def coords(s):
    return ord(s[0])-97, int(s[1])-1

def name(p):
    return chr(97+p[0])+str(p[1]+1)

def groups(stones):
    remain=set(stones)
    parts=[]
    while remain:
        component={remain.pop()}
        while True:
            friends={p for p in remain if any(max(abs(p[0]-q[0]),abs(p[1]-q[1]))==1 for q in component)}
            if not friends: break
            remain-=friends
            component|=friends
        parts.append(component)
    return parts

def moves(own,op):
    result=set()
    for p in own:
        for a in range(8):
            for b in range(8):
                q=a,b
                if p==q or q in own: continue
                dx,dy=a-p[0],b-p[1]
                if dx and dy and abs(dx)!=abs(dy): continue
                if sum((x-p[0])*dy==(y-p[1])*dx for x,y in own|op)!=max(abs(dx),abs(dy)): continue
                if any((x-p[0])*dy==(y-p[1])*dx and min(p[0],a)<=x<=max(p[0],a) and min(p[1],b)<=y<=max(p[1],b) and (x,y)!=q for x,y in op): continue
                result.add((name(p),name(q)))
    return result

def example(black,white,src,dst,expected):
    own,op=(set(map(coords,s.split())) for s in [black,white])
    assert (src,dst) in moves(own,op)
    own.remove(coords(src)); own.add(coords(dst)); op.discard(coords(dst))
    components=len(groups(own)),len(groups(op))
    assert components==expected
    print(f'{src} → {dst}: ink {components[0]} groups; coral {components[1]} groups')

if __name__=='__main__':
    example('e4 a1 h1','c4 g7 g8','e4','c4',(3,1))
    example('b1 b2 f2','c2 g7 h7','f2','c2',(1,1))
    example('b2 b3 e3','a8 g7 h7','e3','c3',(1,2))
