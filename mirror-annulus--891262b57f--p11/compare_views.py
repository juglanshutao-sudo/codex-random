"""Independent paper-to-eye reference for a signed local plate, standard Python."""
import math
import xml.etree.ElementTree as ET

def station(p,g,shift):
    r,d,e=g['radius'],g['distance'],g['eye']
    px,py=p
    rp,re=math.hypot(px,py),math.hypot(shift,d)
    if rp<=r:return None
    eye_angle=math.atan2(shift,d)
    delta=(math.atan2(px,-py)-eye_angle+math.pi)%(2*math.pi)-math.pi
    source_angle=eye_angle+delta
    lo=max(eye_angle-math.acos(r/re),source_angle-math.acos(r/rp))
    hi=min(eye_angle+math.acos(r/re),source_angle+math.acos(r/rp))
    if lo>=hi:return None
    def derivative(theta):
        x,y=r*math.sin(theta),-r*math.cos(theta)
        dist_p=math.hypot(x-px,y-py)
        dist_e=math.hypot(x-shift,y+d)
        return -y*((x-px)/dist_p+(x-shift)/dist_e)+x*((y-py)/dist_p+(y+d)/dist_e)
    if derivative(lo)>1e-9 or derivative(hi)<-1e-9:return None
    for _ in range(45):
        mid=(lo+hi)/2
        if derivative(mid)<0:lo=mid
        else:hi=mid
    phi=(lo+hi)/2
    x,y=r*math.sin(phi),-r*math.cos(phi)
    a,b=math.hypot(x-px,y-py),math.hypot(x-shift,y+d)
    z=e*a/(a+b)
    if not 0<z<=g['height']:return None
    t=(d-r)/(y+d)
    sx,sz=shift+(x-shift)*t,e+(z-e)*t
    pitch=1.6*r/60
    return (sx/pitch+30,40-(sz-.22*r)/pitch)

def expected(svg,g,shift):
    ns={'s':'http://www.w3.org/2000/svg'}
    group=ET.parse(svg).getroot().find('s:g/s:g[@id="paper-ink"]',ns)
    cells=['#fffdf6']*2400
    for path in group:
        color=path.attrib['fill']
        for d in path.attrib['d'].split('Z')[:-1]:
            poly=[]
            for pair in d[1:].split('L'):
                x,y=map(float,pair.split())
                q=station((x-105,109-y),g,shift)
                if q:poly.append(q)
            if len(poly)!=4:continue
            xs,ys=zip(*poly)
            for row in range(max(0,math.floor(min(ys))),min(40,math.ceil(max(ys)))):
                for col in range(max(0,math.floor(min(xs))),min(60,math.ceil(max(xs)))):
                    x,y=col+.5,row+.5
                    inside=False
                    for (a,b),(u,v) in zip(poly,poly[1:]+poly[:1]):
                        if (b>y)!=(v>y) and x<a+(y-b)*(u-a)/(v-b):inside=not inside
                    if inside:cells[row*60+col]=color
    return cells
