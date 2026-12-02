"""V0: compare the first simultaneous retraction on a 2x2 island."""
RING = ((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))

def candidates(black, method):
    out = set()
    for x, y in black:
        n = [(x+dx,y+dy) in black for dx,dy in RING]
        a,b,c,d,e,f,g,h = n
        if method == "zhang-suen":
            transitions = sum(not n[i-1] and n[i] for i in range(8))
            ok = (2 <= sum(n) <= 6 and transitions == 1 and
                  not (a and c and e) and not (c and e and g))
        else:
            crossings = sum((not u) and (v or w) for u,v,w in
                            [(a,b,c),(c,d,e),(e,f,g),(g,h,a)])
            near = min(sum((h or a,b or c,d or e,f or g)),
                       sum((a or b,c or d,e or f,g or h)))
            ok = crossings == 1 and 2 <= near <= 3 and not ((e or f or not h) and g)
        if ok: out.add((x,y))
    return out

square = {(0,0),(1,0),(0,1),(1,1)}
for method in ["zhang-suen","guo-hall"]:
    result = square - candidates(square, method)
    print(method, "2x2 phase 0 retained pixels:", sorted(result), "component survives:", bool(result))
    assert bool(result) == (method == "guo-hall")
