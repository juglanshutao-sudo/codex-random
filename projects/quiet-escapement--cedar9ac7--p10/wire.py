"""Noise-excited circular string with pressure-dependent loss at each round trip."""
import math

import numpy as np


def released_wire(t, frequency, charge, rng):
    rate = 1.0 / t[1]
    size = max(8, round(rate/frequency))
    # A displaced pick and a less regular bridge contact set the initial shape.
    pick = rng.uniform(.16, .37)
    x = np.arange(size)/size
    displacement = np.where(x < pick, x/pick, (1-x)/(1-pick))
    excitation = displacement + (.14+.33*charge)*rng.uniform(-1, 1, size)
    excitation -= excitation.mean()
    spectrum = np.fft.rfft(excitation)
    bins = np.arange(len(spectrum))
    # Per pass: symmetric neighbour averaging damps short wavelengths. The
    # transform evaluates every circulation of that same loop independently.
    smooth = .17 - .10*charge
    damping = np.exp(-1/(frequency*(.15+.48*charge)))
    per_pass = damping*(1-4*smooth*np.sin(math.pi*bins/size)**2)
    sample_position = t*frequency*size
    turns = math.ceil((sample_position[-1]+2)/size)
    states = spectrum[None,:] * per_pass[None,:] ** np.arange(turns)[:,None]
    cycles = np.fft.irfft(states, n=size, axis=1).ravel()
    # Rate conversion keeps the requested pitch between integral delay sizes.
    wave = np.interp(sample_position, np.arange(len(cycles)), cycles)
    return (.28+.42*charge)*wave
