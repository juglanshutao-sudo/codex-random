import numpy as np
r=np.array([[0]])
for i in range(3):
    r=np.block([[4*r,4*r+2],[4*r+3,4*r+1]])
y,x=np.indices((64,64))
high=(x+y)%2==0
s=np.where(high,0.7,0.3)
for p in [0,1,2]:
    b=s>=(r[y%8,(x+p)%8]+0.5)/64
    print('phase',p,'tone',b.mean(),'high minus low',b[high].mean()-b[~high].mean())
