"""Finite-order spectral factor for three real coefficients from clean amplitudes."""
import numpy as np

from fir import amplitudes, root_metrics


def three_tap(magnitude):
    """Return positive-leading, strictly minimum-phase factor and numerical diagnostics."""
    mag = amplitudes(magnitude)
    n = len(mag)
    if n < 4:
        raise ValueError("three samples cannot identify a general real three-tap minimum-phase FIR")
    peak = np.max(mag)
    scaled = mag / peak
    corr = np.fft.ifft(scaled**2).real
    lag2 = corr[2] / 2 if n == 4 else corr[2]
    # The endpoints of a positive-leading real strictly minimum-phase FIR are positive.
    # For odd grids, evaluate A(pi)^2 from the three recovered autocorrelations.
    if n % 2 == 0:
        nyquist = scaled[n//2]
    else:
        power_at_pi = corr[0]-2*corr[1]+2*lag2
        if power_at_pi <= 0:
            raise ValueError("Nyquist power is nonpositive or unresolved at available precision")
        nyquist = np.sqrt(power_at_pi)
    if scaled[0] == 0 or nyquist == 0:
        raise ValueError("DC or Nyquist null excludes strict minimum phase")
    s = (scaled[0]+nyquist)/2
    b = (scaled[0]-nyquist)/2
    disc = s*s-4*lag2
    roundoff = 16*np.finfo(float).eps*(s*s+4*abs(lag2))
    if disc <= roundoff:
        raise ValueError("leading/trailing tap separation unresolved at available precision")
    a = (s+np.sqrt(disc))/2
    h = np.array([a,b,lag2/a])
    residual = float(max(abs(abs(np.fft.fft(h,n))-scaled)))
    if residual > 1e-8:
        raise ValueError(f"samples inconsistent with a noiseless three-tap FIR (residual {residual:.3g})")
    if root_metrics(h)['max_root_radius'] >= 1:
        raise ValueError("strictly interior zeros unresolved at available precision")
    return h*peak, dict(algebraic_grid_residual=residual,
                        relative_tap_separation=float(np.sqrt(disc)/s))
