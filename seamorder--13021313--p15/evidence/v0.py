"""Probe a T-junction and a five-patch spiral on the integer lattice."""
def rect(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]

def whole_seams(patches):
    found=[]
    for axis in (0,1):
        for cut in sorted({p[axis] for poly in patches for p in poly}):
            low, high, split = [], [], False
            for i,poly in enumerate(patches):
                coords=[p[axis] for p in poly]
                if min(coords)<cut<max(coords):
                    split=True
                elif max(coords)<=cut:
                    low.append(i)
                else:
                    high.append(i)
            if not split and low and high:
                found.append(('xy'[axis],cut,low,high))
    return found

t=[rect(0,0,2,4),rect(2,0,4,2),rect(2,2,4,4)]
wind=[rect(0,0,4,2),rect(4,0,6,4),rect(2,4,6,6),rect(0,2,2,6),rect(2,2,4,4)]
assert whole_seams(t)==[('x',2,[0],[1,2])]
assert whole_seams(t[1:])==[('y',2,[0],[1])]
assert not whole_seams(wind)
print('T root:',whole_seams(t),'right child:',whole_seams(t[1:]))
print('Five-patch spiral root:',whole_seams(wind))
