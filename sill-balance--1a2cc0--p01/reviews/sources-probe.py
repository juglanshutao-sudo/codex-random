"""Compare the wet-step reference against the independent linear long-wave solution."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from run import fine_delta
from water import DEFAULT

g, height, time, amplitude, step = 9.81, 0.8, 0.55, 1e-5, 5.0
cl, cr = np.sqrt(g), np.sqrt(g*(1-height))
reflect, transmit = (cl-cr)/(cl+cr), 2*cl/(cl+cr)

def shape(x):
    phase = np.minimum(np.abs((x - 3.5) / 0.85), 1.)
    return np.where(phase < 1, np.cos(np.pi*phase/2)**2, 0.)

def exact(x):
    incoming = shape(x-cl*time) - shape(x+cl*time)
    reflected = reflect*shape(2*step-x-cl*time)
    transmitted = transmit*shape(step+(x-step)*cl/cr-cl*time)
    return amplitude/2*np.where(x < step, cl*(incoming-reflected), cr*transmitted)

case = dict(DEFAULT, height=height, amplitude=amplitude, time=time)
n = 64
samples = (np.arange(n*256)+0.5)*10/(n*256)
truth = exact(samples).reshape(n,256).mean(axis=1)
print("reflection and transmission (surface elevation)", reflect, transmit)
print("reference_cells,peak_flux,relative_profile_error,right_peak,right_peak_exact")
for ref_n in (256, 512, 1024, 2048):
    model = fine_delta(case, ref_n, 1).reshape(n,-1).mean(axis=1)
    error = np.max(abs(model-truth))/np.max(abs(truth))
    print(f"{ref_n},{np.max(abs(model)):.12g},{error:.7g},{max(model[n//2:]):.12g},{max(truth[n//2:]):.12g}")
