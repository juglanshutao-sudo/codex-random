"""Run the predeclared V3 input-filter adequacy benchmark; CSV on stdout."""
import csv
from pathlib import Path
import sys

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model import center_scale, filter_check, fit_rho


def main():
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['model','replicate','fitted_rho','residual_Q','lags','df','p_approx','flag_05'])
    seeds=np.random.SeedSequence(61003).spawn(2)
    for (name,den),seed in zip([('AR1',[1.,-.75]),('AR2',[1.,-.20,-.65])],seeds):
        rng=np.random.default_rng(seed)
        for i in range(200):
            x=lfilter([1.],den,rng.normal(size=591))[500:]
            fitted=fit_rho(center_scale(x))
            diag,_=filter_check(x,fitted)
            r=diag['ljung_box']['fitted']
            writer.writerow([name,i,fitted,r['q'],diag['lags'],r['df'],r['p_approx'],int(r['flag_05'])])


if __name__=='__main__':
    main()
