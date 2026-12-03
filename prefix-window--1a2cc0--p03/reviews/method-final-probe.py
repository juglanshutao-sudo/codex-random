from receiver import Transmission,qpsk
from noise import score,unit_noise
import numpy as np
n=17
tx=Transmission(qpsk(n,123),8,((0,.7+.3j),(3,.4j)))
noise=unit_noise(n,8,123,8)[None,:]
for off in (-5,-6):
 for db in (-5,33):
    out=score(tx,off,db,noise)
    print('held',off,db,[(k, out[k]['expected_mse'],float(out[k]['closure_scaled'][0])) for k in out])
# Assert erasing four bins of a unit-modulus 32-carrier input contributes exactly 4/32.
tx=Transmission(qpsk(32,123),8,((0,1),(4,1)))
for k,r in score(tx,0,40,unit_noise(32,8,123,2)[None,:]).items():
    print('erasure',k,float(r['all_bin_mse'][0]-(28/32)*r['active_mse'][0]))
