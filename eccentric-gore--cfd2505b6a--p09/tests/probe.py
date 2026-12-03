"""First experiment. Unfold two parallel polygon rings with one fixed turn."""
import json, math

def cross_point(a,b,r,s):
    d=abs(b-a)
    x=(r*r-s*s+d*d)/(2*d)
    return a+(b-a)/d*(x+1j*math.sqrt(max(0,r*r-x*x)))

def probe(n):
    def verts(r,dx,z):
        return [(dx+r*math.cos(i*2*math.pi/n),r*math.sin(i*2*math.pi/n),z) for i in range(n+1)]
    low,up=verts(150,0,0),verts(75,75,200)
    lt,ut=0j,-200j
    residuals=[]
    for i in range(n):
        cb=math.dist(low[i],low[i+1])
        ct=math.dist(up[i],up[i+1])
        diag=math.dist(up[i],low[i+1])
        gen=math.dist(low[i+1],up[i+1])
        nb=cross_point(lt,ut,cb,diag)
        nt=cross_point(nb,ut,gen,ct)
        residuals.extend((abs(abs(nb-lt)-cb),abs(abs(nt-ut)-ct),abs(abs(nb-ut)-diag),abs(abs(nb-nt)-gen)))
        lt,ut=nb,nt
    lines=[math.dist(a,b) for a,b in zip(low,up)]
    return dict(n=n, min_generator=min(lines),max_generator=max(lines), max_edge_error=max(residuals),seam_end_distance=abs(lt),outer_circle_shortfall=300*math.pi-cb*n)
if __name__=='__main__':
    print(json.dumps([probe(i) for i in [12,48]],indent=2))
