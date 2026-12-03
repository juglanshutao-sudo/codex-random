"""Matched-input comparison and an explicit ambiguity witness for very short grids."""
import numpy as np

from fir import reconstruct, relative_error, root_metrics
from spectral_factor import three_tap


def ambiguity_cases():
    a,b = np.array([1.,-.2,.1]), np.array([1.,.1,-.2])
    rows=[]
    for n in (3,4,5,16,256):
        mag = abs(np.fft.fft(a,n))
        other = abs(np.fft.fft(b,n))
        cep = reconstruct(mag)[:3]
        error_a,error_b = None,None
        if n>=4:
            estimate,_ = three_tap(mag)
            error_a,error_b = relative_error(estimate,a),relative_error(estimate,b)
        rows.append(dict(N=n,true_A_max_root=root_metrics(a)['max_root_radius'],
                         true_B_max_root=root_metrics(b)['max_root_radius'],
                         max_amplitude_difference=max(abs(mag-other)),
                         cepstral_error_A=relative_error(cep,a),cepstral_error_B=relative_error(cep,b),
                         algebraic_error_A=error_a,algebraic_error_B=error_b,
                         algebraic_status='underdetermined' if n==3 else 'fit A'))
    return rows
