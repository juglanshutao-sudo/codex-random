"""Bounded memory pilot: does coherent, interior measurement recover foldback?"""
import numpy as np

print("source,target,hz,linear_total_db,long_total_db")
for source, target, hz in [(48000,16000,10500), (44100,16000,10500),
                           (48000,44100,23500), (48000,16000,7840), (48000,16000,6000)]:
    ratio = target / source
    time = np.arange(-source//50, 12*source//100)
    x = np.sin(2*np.pi*hz*time/source + 0.31)
    pos = np.arange(target//10) * source/target
    linear = np.interp(pos, time, x)
    radius = int(np.ceil(32/ratio))
    indices = np.floor(pos).astype(int)[:,None] + np.arange(-radius, radius+1)
    dist = pos[:,None]-indices
    window = np.where(abs(dist)<radius, 0.5+0.5*np.cos(np.pi*dist/radius), 0)
    weights = 0.91*ratio*np.sinc(0.91*ratio*dist)*window
    long = (x[indices-time[0]]*weights).sum(1)/weights.sum(1)
    readings = [20*np.log10(np.linalg.norm(y)/np.sqrt(len(y)/2)) for y in (linear,long)]
    print(f"{source},{target},{hz},{readings[0]:.5f},{readings[1]:.5f}")
