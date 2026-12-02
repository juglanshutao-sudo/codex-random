"""Independent identities used to check array indexing, units, and censoring."""
import numpy as np
from imaging import N, baselines, beams, clean, dirty_map, extract, observe, score, visibility

def main():
    uv = baselines(28, 0)
    psf, gaussian = beams(uv)
    assert len(np.unique(uv, axis=0)) == 28
    assert abs(psf[N//2,N//2] - 1) < 1e-12
    pos = (3,61)
    dirty, vis = observe(uv,[pos],[1.25],0.,0)
    rolled = np.roll(psf,np.subtract(pos,N//2),axis=(0,1))
    error = np.max(abs(dirty - 1.25*rolled))
    assert error < 1e-12
    rec = clean(dirty,psf,gaussian,1e-7)
    predicted = np.fft.ifft2(np.fft.fft2(rec.model)*np.fft.fft2(np.fft.ifftshift(psf))).real
    identity = np.max(abs(dirty - predicted - rec.residual))
    assert identity < 1e-12 and abs(rec.model[pos]-1.25)<1e-6
    cat=extract(rec.restored,.01)
    assert len(cat)==1 and cat[0][0]==pos
    measured, false=score([(5,5),(33,33)], [1.,.21], [((5,5),.98),((34,34),.21)])
    assert measured[0][0] and not measured[1][0] and measured[1][1]==0 and false==1
    alias=baselines(112,7,alias=True)
    assert len(alias)==112 and np.all(alias[:,1]%2==0)
    discrepancy=np.max(abs(visibility(alias,[(3,12)],[1.])-visibility(alias,[(3,44)],[1.])))
    assert discrepancy<1e-12
    print(f"Offset impulse max error {error:.3g}; residual identity {identity:.3g}; alias difference {discrepancy:.3g}.")
    print("Conjugate pair count, unit peak, CLEAN flux, source association, missed flux, alias checks passed.")

if __name__=='__main__':
    main()
