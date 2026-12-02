"""Independent small-fixture truth: product-polytope edge/plane intersections.

No wrench_fixture, NumPy, SciPy, LP, production support or replayer imports.
The input must be a canonical SI design dictionary. At most five active contacts.
"""
from fractions import Fraction as F
from itertools import product
import math


def _q(x):return F.from_float(float(x))
def _cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def convex_hull(points):
    points=sorted(set(points))
    if len(points)<2:return points
    def boundary(items):
        stack=[]
        for p in items:
            while len(stack)>1 and _cross(stack[-2],stack[-1],p)<=0:stack.pop()
            stack.append(p)
        return stack
    return boundary(points)[:-1]+boundary(reversed(points))[:-1]


def area(poly):
    return abs(sum((a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])),F(0)))/2 if len(poly)>2 else F(0)


def slice_vertices(data,moment):
    if data['units']!={'position':'m','force':'N','moment':'N*m'}:raise ValueError('oracle expects canonical SI data')
    origin=list(map(_q,data['reference_origin']));triangles=[]
    for c in data['contacts']:
        if not c['enabled'] or c['normal_cap']==0:continue
        x,y=(_q(v)-o for v,o in zip(c['position'],origin));nx,ny=map(_q,c['normal']);mu=_q(c['mu']);cap=_q(c['normal_cap'])
        vertices=[(F(0),F(0),F(0))]
        for sign in [-1,1]:
            fx=cap*(nx-sign*mu*ny);fy=cap*(ny+sign*mu*nx)
            vertices.append((fx,fy,x*fy-y*fx))
        triangles.append(vertices)
    if len(triangles)>5:raise ValueError('independent exponential oracle limited to five active contacts')
    states=list(product(range(3),repeat=len(triangles)));b=-_q(moment)
    vertices={state:tuple(sum((triangles[i][j][axis] for i,j in enumerate(state)),F(0)) for axis in range(3)) for state in states}
    points=[];edges=0
    for state,w in vertices.items():
        if w[2]==b:points.append((-w[0],-w[1]))
        for i in range(len(triangles)):
            for replacement in range(state[i]+1,3):
                changed=state[:i]+(replacement,)+state[i+1:];other=vertices[changed];edges+=1
                if other[2]==w[2]:continue
                t=(b-w[2])/(other[2]-w[2])
                if 0<=t<=1:points.append(tuple(-(w[j]+t*(other[j]-w[j])) for j in (0,1)))
    poly=convex_hull(points)
    return {'vertices':poly,'area':area(poly),'product_vertices':len(states),'product_edges':edges}


def point_distance2(point,poly):
    if not poly:return None
    if len(poly)==1:return sum(((a-b)**2 for a,b in zip(point,poly[0])),F(0))
    if len(poly)>2 and all(_cross(a,b,point)>=0 for a,b in zip(poly,poly[1:]+poly[:1])):return F(0)
    distances=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        e=(b[0]-a[0],b[1]-a[1]);length=e[0]**2+e[1]**2
        if not length:continue
        t=max(F(0),min(F(1),((point[0]-a[0])*e[0]+(point[1]-a[1])*e[1])/length))
        distances.append((point[0]-a[0]-t*e[0])**2+(point[1]-a[1]-t*e[1])**2)
    return min(distances)


def directed_distance2(source,target):
    if not source:return F(0)
    if not target:return None
    return max(point_distance2(p,target) for p in source)


def distance_n(source,target):
    value=directed_distance2(source,target)
    return None if value is None else math.sqrt(float(value))
