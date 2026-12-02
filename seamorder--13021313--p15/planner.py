"""Find full separating chords, reversing the cuts to obtain assembly order."""
from geometry import edges, identity, line, value


class Blocked(Exception):
    def __init__(self, region, barriers):
        self.region = region
        self.barriers = barriers


def solve(outline, pieces):
    next_step = 0
    def divide(region):
        nonlocal next_step
        if len(region) == 1:
            return {'piece':region[0]}
        supports = sorted({line(a,b) for k in region for a,b in edges(pieces[k])})
        reasons = []
        for axis in supports:
            minus, plus, contacts = [], [], []
            crossing = None
            for k in region:
                offsets = [value(axis,p) for p in pieces[k]]
                if min(offsets) < 0 < max(offsets):
                    crossing = k
                    break
                (plus if max(offsets)>0 else minus).append(k)
                contacts.extend(p for p,s in zip(pieces[k], offsets) if s == 0)
            if crossing is not None:
                reasons.append({'line':list(axis),'crosses':crossing})
            elif not (minus and plus):
                reasons.append({'line':list(axis),'outside':True})
            else:
                lo, hi = divide(minus), divide(plus)
                next_step += 1
                return {'step':next_step, 'children':[lo,hi],
                        'seam':[list(min(contacts)), list(max(contacts))]}
        raise Blocked(region,reasons)

    cert = {'format':'seamorder-1','block':identity(outline,pieces)}
    try:
        cert.update(kind='slicing', tree=divide(list(pieces)))
    except Blocked as exc:
        cert.update(kind='blocked', region=exc.region, barriers=exc.barriers)
    return cert


def tree_depth(node):
    if 'piece' in node:
        return 0
    return 1+max(map(tree_depth,node['children']))


def minimum_depth(outline, pieces):
    """Try depth bounds from the leaf-capacity lower bound, preserving exactness."""
    from functools import lru_cache
    cert = solve(outline,pieces)
    if cert['kind']!='slicing' or len(pieces)==1:
        return cert
    names = list(pieces)
    axes = sorted({line(a,b) for poly in pieces.values() for a,b in edges(poly)})
    profiles = []
    for axis in axes:
        left = right = crossed = 0
        for i,name in enumerate(names):
            values = [value(axis,p) for p in pieces[name]]
            if min(values)<0<max(values):
                crossed |= 1<<i
            elif max(values)>0:
                right |= 1<<i
            else:
                left |= 1<<i
        profiles.append((axis,left,right,crossed))

    # A remaining h rounds can contain at most 2**h leaves. The memo key
    # includes h because an unsuccessful bound can succeed at a larger height.
    @lru_cache(None)
    def bounded(mask,h):
        if mask & (mask-1)==0:
            return {'piece':names[mask.bit_length()-1]}
        if h==0:
            return None
        capacity = 1<<(h-1)
        choices=[]
        for axis,left,right,crossed in profiles:
            if mask & crossed:
                continue
            lo,hi = mask & left,mask & right
            if lo and hi:
                size=max(bin(lo).count('1'),bin(hi).count('1'))
                if size<=capacity:
                    choices.append((size,axis,lo,hi))
        for _,axis,lo,hi in sorted(choices):
            a = bounded(lo,h-1)
            if a is None:
                continue
            b = bounded(hi,h-1)
            if b is not None:
                contacts = [p for i,name in enumerate(names) if mask & (1<<i)
                            for p in pieces[name] if value(axis,p)==0]
                return {'children':[a,b],'seam':[list(min(contacts)),list(max(contacts))]}
        return None

    mask=(1<<len(names))-1
    lower=(len(names)-1).bit_length()
    for bound in range(lower,tree_depth(cert['tree'])):
        tree=bounded(mask,bound)
        if tree is not None:
            count=0
            def number(node):
                nonlocal count
                if 'children' in node:
                    for child in node['children']:
                        number(child)
                    count+=1
                    node['step']=count
            number(tree)
            cert['tree']=tree
            break
    return cert
