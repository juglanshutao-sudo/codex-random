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
