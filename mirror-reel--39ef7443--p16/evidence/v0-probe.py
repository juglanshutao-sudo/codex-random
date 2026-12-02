from math import sin,cos,tan,atan2,sqrt,pi
N=12;p=2*pi/N
def trace(turn,bias=0):
 # Horizontal plane; observer at (0,3); cast toward the near facet.
 eye=(0,3); dx,dy=bias,-2.5;hits=[]
 for i in range(N):
  a=turn-i*p;nx,ny=sin(a),cos(a)
  den=dx*nx+dy*ny
  if den>=0:continue
  t=(.5-eye[1]*ny)/den; x,y=t*dx,3+t*dy
  if t>0 and abs(x*ny-y*nx)<=.5*tan(p/2)+1e-9:hits.append((t,i,x,y,nx,ny))
 t,i,x,y,nx,ny=min(hits);j=dx*nx+dy*ny
 rx,ry=dx-2*j*nx,dy-2*j*ny
 a=rx*rx+ry*ry;b=x*rx+y*ry
 z=(-b+sqrt(b*b+a*(1-x*x-y*y)))/a
 alpha=atan2(x+rx*z,y+ry*z)
 k=round((turn-alpha)/p)
 rel=(alpha-(turn-k*p))/p
 return i,k%N,rel
for i in range(N):
 assert trace(i*p)[:2]==(i,i)
assert all(trace(s*pi/180)[0]==trace(s*pi/180)[1] for s in [j/10 for j in range(3600)] if s%30!=15)
assert trace(0,.05)[2]>0>trace(0,-.05)[2]
print('center facet and strip agree in 3,588 non-tie samples. Increasing observer x advances reflected artwork x.')
