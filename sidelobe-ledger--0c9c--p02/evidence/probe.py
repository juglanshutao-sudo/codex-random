import numpy as np
n=65
rng=np.random.default_rng(20261202)
v,u=np.indices((n,n))-n//2
for count in (28,112):
    pool=np.argwhere((np.hypot(v,u)<16)&((v>0)|((v==0)&(u>0))))
    keep=pool[rng.choice(len(pool),count,replace=False)]-n//2
    mask=np.zeros((n,n))
    mask[keep[:,0]%n,keep[:,1]%n]=1
    mask[-keep[:,0]%n,-keep[:,1]%n]=1
    psf=np.fft.fftshift(np.fft.ifft2(mask).real)*n*n/(2*count)
    sources=np.zeros((n,n))
    sources[32,32]=1
    sources[32,36]=0.21
    dirty=np.fft.ifft2(np.fft.fft2(sources)*mask).real*n*n/(2*count)
    oracle=psf[32,36]+.21
    print('pairs',count,'PSF peak',psf[32,32],'PSF at +4',psf[32,36],'dirty at weak',dirty[32,36],'formula mismatch',abs(oracle-dirty[32,36]))
