"""Distances between disks and unions of round stroked segments, in millimeters."""
from itertools import product

def dot(a, b):
    return (a.conjugate() * b).real

def cross(a, b):
    return (a.conjugate() * b).imag

def project(p, a, b):
    v = b - a
    return a if v == 0 else a + v * max(0, min(1, dot(p-a,v)/abs(v)**2))

def closest(a,b,c,d):
    v,w=b-a,d-c
    det=cross(v,w)
    if det:
        t,u=cross(c-a,w)/det,cross(c-a,v)/det
        if 0<=t<=1 and 0<=u<=1:
            p=a+t*v
            return p,p
    pairs=[(a,project(a,c,d)),(b,project(b,c,d)),(project(c,a,b),c),(project(d,a,b),d)]
    return min(pairs,key=lambda k:abs(k[0]-k[1]))

def clearance(vertices, radius, others, other_radius):
    def segments(v):
        return list(zip(v,v[1:])) or [(v[0],v[0])]
    pairs=(closest(*s,*t) for s,t in product(segments(vertices),segments(others)))
    p,q=min(pairs,key=lambda k:abs(k[1]-k[0]))
    length=abs(q-p)
    if length <= radius+other_radius:
        x=p+(q-p)*min(1,radius/length) if length else p
        return 0.,x,x
    unit=(q-p)/length
    return length-radius-other_radius,p+unit*radius,q-unit*other_radius
