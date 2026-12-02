"""Check a certificate without invoking the planner or its recursive search."""
from geometry import area2, edges, hull, identity, line, turn, value


def require(test, msg):
    if not test:
        raise ValueError('invalid witness: ' + msg)


def integer_point(p):
    return isinstance(p,list) and len(p)==2 and all(type(x) is int for x in p)


def verify(outline, pieces, cert):
    require(isinstance(cert,dict) and cert.get('format')=='seamorder-1', 'format')
    require(cert.get('block')==identity(outline,pieces), 'block digest')
    base = {'format','block','kind'}
    if cert.get('kind') == 'blocked':
        require(set(cert)==base|{'region','barriers'}, 'obstruction fields')
        verify_blocked(pieces,cert)
        return 'verified obstruction, ' + str(len(cert['region'])) + ' trapped pieces'
    require(cert.get('kind')=='slicing' and set(cert)==base|{'tree'}, 'plan fields')
    used, steps = set(), set()
    def join(node):
        require(isinstance(node,dict), 'bad tree node')
        if set(node)=={'piece'}:
            k = node['piece']
            require(isinstance(k,str) and k in pieces and k not in used, 'missing or repeated patch')
            used.add(k)
            return pieces[k], 0, 0
        require(set(node)=={'step','children','seam'}, 'join fields')
        kids, seg, n = node['children'], node['seam'], node['step']
        require(isinstance(kids,list) and len(kids)==2, 'two children required')
        require(isinstance(seg,list) and len(seg)==2 and all(map(integer_point,seg)), 'seam endpoints')
        require(type(n) is int and 1<=n<len(pieces) and n not in steps, 'step number')
        steps.add(n)
        (left,i,da), (right,j,db) = map(join, kids)
        require(max(i,j)<n,'join precedes a child')
        a,b = map(tuple,seg)
        require(a<b,'canonical nonzero seam required')
        # Each child hull must have exactly this FULL supporting edge. This
        # checks T-junctions after child assembly and catches shortened seams.
        for part in (left,right):
            require(any({c,d}=={a,b} for c,d in edges(part)), 'seam is not a full child edge')
        side1 = next(turn(a,b,p) for p in left if turn(a,b,p))
        side2 = next(turn(a,b,p) for p in right if turn(a,b,p))
        require(side1*side2<0,'children lie on the same side')
        merged = hull(left+right)
        require(area2(merged)==area2(left)+area2(right), 'joined patch is not convex')
        return merged,n,1+max(da,db)
    result,_,depth = join(cert['tree'])
    require(used==set(pieces) and result==outline,'tree must assemble the whole block')
    return f'verified {len(steps)} joins, {len(used)} pieces, depth {depth}'


def verify_blocked(pieces, cert):
    region, barriers = cert['region'], cert['barriers']
    require(isinstance(region,list) and 2<=len(region)<=len(pieces) and
            all(isinstance(k,str) and k in pieces for k in region) and
            len(set(region))==len(region),'invalid obstruction region')
    boundary = hull(p for k in region for p in pieces[k])
    require(area2(boundary)==sum(area2(pieces[k]) for k in region), 'obstruction must tile a convex region')
    external = {line(a,b) for a,b in edges(boundary)}
    remaining = {line(a,b) for k in region for a,b in edges(pieces[k])}
    require(isinstance(barriers,list) and len(barriers)==len(remaining),'incomplete list of lines')
    for item in barriers:
        require(isinstance(item,dict) and isinstance(item.get('line'),list) and
                len(item['line'])==3 and all(type(v) is int for v in item['line']), 'bad line')
        axis = tuple(item['line'])
        require(axis in remaining,'missing or repeated supporting line')
        remaining.remove(axis)
        if axis in external:
            require(set(item)=={'line','outside'} and item['outside'] is True, 'expected exterior edge')
        else:
            k=item.get('crosses')
            require(set(item)=={'line','crosses'} and isinstance(k,str) and k in region,'missing blocking patch')
            side = [value(axis,p) for p in pieces[k]]
            require(min(side)<0<max(side),'named patch does not cross line')
