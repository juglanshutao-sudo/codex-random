"""V0 cross-section experiment. Every ray points from an eye to the z=0 baseline."""
import csv
import math
from pathlib import Path

def nearest(eye, distance, target, edges):
    dx, dz = target - eye, -distance
    candidates = []
    for i, ((x, z), (xx, zz)) in enumerate(zip(edges, edges[1:])):
        ax, az = xx-x, zz-z
        det = dx*az-dz*ax
        if abs(det)<1e-10:
            continue
        t = ((x-eye)*az-(z-distance)*ax)/det
        f = ((x-eye)*dz-(z-distance)*dx)/det
        if t>0 and 0<=f<=1:
            candidates.append((t,i,f))
    return sorted(candidates)

def main():
    dest=Path(__file__).with_name('probe.csv')
    with dest.open('w',newline='') as fp:
        out=csv.writer(fp)
        out.writerow(('eye_x','eye_z','baseline_x','intersections','nearest_face_zero_based','fraction','ray_parameter'))
        for x in (-108,-80,80,108):
            angle=math.radians(52)
            points=[((i-4)*12*math.cos(angle),(i%2)*12*math.sin(angle)) for i in range(9)]
            for k in range(-28,29):
                hits=nearest(x,80,k+0.19,points)
                if hits:
                    t,i,f=hits[0]
                    out.writerow((x,80,k+0.19,len(hits),i,round(f,6),round(t,6)))
    print('saved',dest.name)

if __name__=='__main__':
    main()
