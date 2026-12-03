"""Numerical acceptance checks for the bundled reference experiment (stdlib + NumPy)."""
import csv
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from fir import impulse, reconstruct, relative_error
from probe import probe

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def read_csv(name):
    with (OUT/name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    p = probe()
    assert p['analytic_prefix_gap'] == p['observed_prefix_gap'] == .609375
    assert abs(p['uncorrected_reflection_error']-.6)<1e-12
    # Known integer oracle after scaling: [1,-1/2] convolved with [1,+1/4].
    np.testing.assert_array_equal(impulse([[.5],[-.25]]),[1.,-.25,-.125])
    np.testing.assert_array_equal(impulse([[.5],[-.25]],3),[.125,.25,-1.])
    # Odd and even lifters have different highest positive-time bins.
    for n in [63,64]:
        taps=np.array([1.,-.35])
        assert relative_error(reconstruct(abs(np.fft.fft(taps,n)))[:2],taps)<1e-12
    try:
        reconstruct([0,1,1])
    except ValueError as exc:
        assert "undefined" in str(exc)
    else:
        raise AssertionError("sampled null should report undefined log")
    assert np.isfinite(reconstruct([0,1,1],1e-3)).all()
    members, prefixes, rows = map(read_csv, ["members.csv","prefixes.csv","sweep.csv"])
    assert len(members)==16 and len(prefixes)==112 and len(rows)==176
    assert max(float(x['heldout_magnitude_error']) for x in members)<1e-10
    assert max(float(x['largest_prefix_excess']) for x in members)<1e-10
    assert max(float(x['total_energy_rel_error']) for x in members)<1e-10
    def case(r,n,offset=0,floor=0):
        return next(x for x in rows if (float(x['radius']),int(x['N']),float(x['bin_offset']),
                                        float(x['floor']))==(r,n,offset,floor))
    assert float(case(.75,256)['coefficient_error'])<1e-8
    stress=case(.9999,256)
    assert .019<float(stress['coefficient_error'])<.020
    assert float(stress['periodic_fit_error'])<1e-12
    assert float(stress['heldout_peak_relative_error'])>.01
    assert float(case(.9999,16384)['coefficient_error'])<1e-3
    assert float(case(.9999,16384,0,.001)['coefficient_error'])>1e-3
    invocation = [sys.executable,"-B",str(ROOT/"from_amplitude.py"), str(OUT/"amplitude.csv"),"--length","7"]
    result=subprocess.run(invocation,capture_output=True,text=True,check=True)
    estimates=np.array([float(x['recovered']) for x in csv.DictReader(result.stdout.splitlines())])
    analytic=[float(x['analytic_minimum']) for x in read_csv('recovered.csv')]
    assert relative_error(estimates,analytic)<1e-10
    summary=json.loads((OUT/'summary.json').read_text())
    with wave.open(str(OUT/'before-after.wav')) as s:
        assert s.getparams()[:4]==(1,2,24000,65088)
        samples=np.frombuffer(s.readframes(s.getnframes()),dtype='<i2').astype(float)
    # A,A,B,B are separated by .42 s. Directly measure the first two packets of each.
    start=10080
    clip_length=6*576+216
    stride=clip_length+start
    fractions=[]
    for i in [0,2]:
        clip=samples[start+i*stride:start+i*stride+clip_length]
        fractions.append(np.dot(clip[:2*576],clip[:2*576])/np.dot(clip,clip))
    assert abs(fractions[0]-summary['analytic_prefix'])<2e-5
    assert abs(fractions[1]-summary['selected_prefix'])<2e-5
    print(f"OK: 16 members, 112 prefixes, 176 recovery cases; decoded WAV first-2 fractions {fractions[0]:.6f}, {fractions[1]:.6f}")


if __name__ == "__main__":
    main()
