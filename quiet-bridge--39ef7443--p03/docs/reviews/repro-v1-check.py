"""Compute explicit Fourier magnitudes with/without packets or bridge-sign changes."""
import numpy as np
from quietbridge import packets

n, hop, gap = 128, 32, 192
idx = np.arange(n)
win = np.exp(-.5*((idx-(n-1)/2)/(n/6))**2)
fourier = np.exp(-2j*np.pi*np.arange(n//2+1)[:,None]*idx/n)/np.sqrt(n)
starts = np.arange(0,1025,hop)[:,None]+idx
def mag(signal):
    return abs((np.pad(signal,n//2)[starts]*win) @ fourier.T)
def dist(left,right):
    return np.linalg.norm(mag(left)-mag(right))
for seed in (7,733,796):
    pkt = packets('tone',gap,.01,seed)
    plus,minus = pkt.plus,pkt.minus
    first,last = 512-gap//2,512+gap//2
    bridge = plus.copy()
    bridge[:first] = 0
    bridge[last:] = 0
    reverse_marker = bridge.copy()
    reverse_marker[512:] *= -1
    packet_only = plus.copy()
    packet_only[last:] *= -1
    print('seed, full pair, isolated bridge, flip packet with bridge fixed, no bridge',
          seed, *(f'{d:.15g}' for d in (dist(plus,minus),dist(bridge,reverse_marker),
                                         dist(plus,packet_only),dist(plus-bridge,minus-reverse_marker))))
    assert np.allclose(mag(plus)-mag(minus),mag(bridge)-mag(reverse_marker),rtol=0,atol=2e-15)
