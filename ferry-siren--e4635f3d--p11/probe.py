"""Independent time, frequency and oversampling controls for the shared spindle."""
import json
import numpy as np
from scipy import signal

from siren import aperture_axis, spindle


def evaluate():
    sr = 24000
    def flow(n, rate, os, remove=False):
        angles = list(np.arange(n)*360/n)
        if remove:
            del angles[0]
        axis = aperture_axis(dict(degrees=angles, nozzle_width=3, hole_width=5))
        time = np.arange(2*rate*os)/(rate*os)
        turns = spindle(time, [[0,20],[2,20]], 0)
        return signal.resample_poly(np.interp((turns%1)*360,*axis),1,os,window=("kaiser",9))
    result = {}
    for n in (8,12):
        a = flow(n,sr,4)
        # Omit both boundaries for the spectrum; a periodic one-second interior.
        block = a[sr//2:sr//2+sr]
        amp = np.abs(np.fft.rfft(block-block.mean()))
        peak = int(np.argmax(amp))
        indices = signal.find_peaks(a[:sr//5], height=.97, distance=sr/(20*n)*.8)[0]
        # Compare rising half-amplitude crossings with independently calculated entry angles.
        edges = np.flatnonzero((a[:-1]<.5)&(a[1:]>=.5))
        predicted = np.rint((np.arange(1,n*39)/(20*n) - 2.5/(360*20))*sr)
        timing = max(min(abs(edges+1-i)) for i in predicted)
        assert peak == 20*n and timing <= 2 and len(indices)>=n*3
        result[f"{n}_holes"] = dict(peak_Hz=peak, worst_half_open_error_samples=int(timing))
    probe = flow(8,sr,4,True)
    rising = np.flatnonzero((probe[:-1] < .5) & (probe[1:] >= .5))+1
    per_turn = np.histogram(rising/sr,bins=np.arange(0,2.001,.05))[0][1:-1]
    assert np.all(per_turn==7)
    gaps = np.diff(rising); big = rising[:-1][gaps > sr/(20*8)*1.5]
    assert np.max(np.abs(np.diff(big)-sr/20))<=1
    result["one_hole_removed"] = dict(measured_turns=len(per_turn), openings_per_turn=7,
                                        long_gap_interval_samples=float(np.median(np.diff(big))))
    # True resynthesis at double base sample rate, then independent downconversion.
    low = flow(12,sr,4)
    high = signal.resample_poly(flow(12,2*sr,4),1,2,window=("kaiser",9))
    sl=slice(512,-512)
    err = 10*np.log10(np.mean((low[sl]-high[sl])**2)/np.mean(high[sl]**2))
    assert err < -45
    result["double_rate_reference_error_dB"] = float(err)
    t = np.array([0,1,2,3])
    aa = spindle(t, [[0,1],[2,9],[3,3]], 90)
    assert np.allclose(aa,[.25,3.25,10.25,16.25])
    result["ramp_known_turns"] = aa.tolist()
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(),indent=2))
