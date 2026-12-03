"""Re-read exported amplitudes and test both estimators through the public CLI."""
import csv
import io
from pathlib import Path
import subprocess
import sys

import numpy as np

from fir import relative_error
from spectral_factor import three_tap


ROOT = Path(__file__).resolve().parent


def cli(name, method):
    return subprocess.run([sys.executable,'-B',str(ROOT/'from_amplitude.py'),str(ROOT/'results'/name),
                           '--length','3','--method',method],capture_output=True,text=True)


def values(proc):
    proc.check_returncode()
    return np.array([float(r['recovered']) for r in csv.DictReader(io.StringIO(proc.stdout))])


def main():
    true = np.array([1,-2*.9999*np.cos(np.pi/4),.9999**2])
    cep = cli('matched-256.csv','cepstrum')
    alg = cli('matched-256.csv','three-tap')
    e1,e2 = relative_error(values(cep),true),relative_error(values(alg),true)
    assert e1>.019 and e2<1e-10 and '(outside)' in cep.stderr and '(inside)' in alg.stderr
    print(f"N=256 aligned r=.9999 coefficient errors: cepstrum {e1:.12g}, factor {e2:.12g}")
    print(cep.stderr.strip()); print(alg.stderr.strip())
    a,b = np.array([1,-.2,.1]),np.array([1,.1,-.2])
    observed=np.array([float(r['amplitude']) for r in csv.DictReader((ROOT/'results/ambiguous-3.csv').read_text().splitlines())])
    assert max(abs(observed-abs(np.fft.fft(a,3))))==max(abs(observed-abs(np.fft.fft(b,3))))==0
    estimate=values(cli('ambiguous-3.csv','cepstrum'))
    refused=cli('ambiguous-3.csv','three-tap')
    assert refused.returncode==2 and 'cannot identify' in refused.stderr and not refused.stdout
    print(f"N=3 identical input; cepstral errors A {relative_error(estimate,a):.8f}, B {relative_error(estimate,b):.8f}")
    # N=4 Nyquist-lag folding and odd-N endpoint extrapolation, with both signs of h2.
    for h in [a,b,np.array([1,.4,.2])]:
        for n in [4,5,15,256]:
            recovered,_=three_tap(abs(np.fft.fft(h,n)))
            assert relative_error(recovered,h)<1e-12
    for invalid in [[1,1,0,1], abs(np.fft.fft([1.,.2,-.1,.3],16))]:
        try:
            three_tap(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid model should be rejected")
    rows=list(csv.DictReader((ROOT/'results/sweep.csv').read_text().splitlines()))
    clean=[row for row in rows if float(row['floor'])==0]
    assert len(clean)==88 and all(not row['algebraic_error'] for row in rows if float(row['floor'])>0)
    largest=max(float(row['algebraic_error']) for row in clean)
    assert largest<1e-10
    print(f"matched clean cases={len(clean)}, largest algebraic error={largest:.12g}")
    for row in clean:
        if row['N']=='256' and row['radius'] in ['0.75','0.9999']:
            print(row['radius'], row['bin_offset'], row['coefficient_error'], row['algebraic_error'],
                  row['max_root_radius'], row['algebraic_max_root'])


if __name__=="__main__":
    main()
