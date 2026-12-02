import numpy as np
from time import perf_counter
n=128
k=3*n//8
rng=np.random.default_rng(20261202)
coord=np.arange(n)
yy,xx=np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n,indexing='ij')
rr=np.rint(np.hypot(yy,xx))
mask=rr==k
template=np.fft.ifft2(np.fft.fft2(rng.normal(size=(n,n)))*(np.hypot(xx,yy)<=n//5)).real
template-=template.mean()
template*=.5/abs(template).max()
rows=[]
for amp in [0,.03,.12]:
 result=[]
 stripe=amp*np.cos(2*np.pi*k*coord/n)
 for i in range(24):
  mu=30*(1+template+stripe)
  fa=rng.poisson(mu)
  a=rng.binomial(fa,.5)
  b=fa-a
  half=rng.poisson(mu/2)
  def cf(im1,im2):
   f,g=[np.fft.fft2(i)[mask] for i in (im1,im2)]
   return np.vdot(f,g).real/(np.linalg.norm(f)*np.linalg.norm(g))
  result.append([cf(a,b),cf(half,rng.poisson(mu/2))]+[cf(half,np.roll(rng.poisson(15*(1+np.roll(template,s,axis=1)+stripe)),-s,axis=1)) for s in (2,8)])
 result=np.array(result)
 rows.append((amp,result.mean(0).round(3).tolist(),(result>1/7).mean(0).round(3).tolist()))
print('N 128; stripe ring',k,'ring bins',int(mask.sum()),'; target max radius',n//5)
print('deterministic above cutoff energy fraction',np.sum(np.abs(np.fft.fft2(template))[np.hypot(yy,xx)>n//5]**2)/np.sum(np.abs(np.fft.fft2(template))**2))
for row in rows: print(*row)
