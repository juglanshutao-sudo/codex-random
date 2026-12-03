"""Four original performances composed from impacts, filtered noise and wheel modes."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 24000

def clock(seconds):
    return np.arange(round(RATE * seconds)) / RATE

def noise(t, rng, band):
    raw = rng.normal(size=len(t))
    filtered = sosfilt(butter(2, band, btype="bandpass", fs=RATE, output="sos"), raw)
    return filtered / max(np.std(filtered), 1e-6)

def attack(t, length):
    return np.minimum(t / length, 1.0)

def lay(track, sec, signal):
    i = int(round(sec * RATE))
    n = min(len(signal), len(track) - i)
    track[i:i+n] += signal[:n]

def footsteps(rng):
    track = np.zeros(len(clock(13.55)))
    # Heel, then sole. The caesura after 5.68 is the performer's hesitation.
    beats = [0, .66, 1.29, 1.89, 2.50, 3.04, 3.62, 4.20, 4.77, 5.32,
             5.68, 7.83, 8.44, 9.49, 10.37, 11.20, 12.07, 13.01]
    for i, b in enumerate(beats):
        t = clock(.40)
        amp = [.80, 1, .82, .94][i % 4] * (.75 if i in (10,11,17) else 1)
        phase = 2*np.pi*(67*t + 2.3*(1-np.exp(-t/.021)))
        heel = np.sin(phase)*np.exp(-t/.047) + .22*noise(t,rng,[350,2200])*np.exp(-t/.025)
        sole = .25*noise(t,rng,[550,3600])*np.exp(-t/.043) + .20*np.sin(2*np.pi*90*t)*np.exp(-t/.048)
        lay(track,b,.57*amp*heel*attack(t,.0015))
        lay(track,b+.085+.012*(i%2),.57*amp*sole*attack(t,.005))
    return track

def buckle(rng):
    track = np.zeros(len(clock(1.45)))
    for at, amp, rate in [(0,.12,1),(.23,.09,.8),(.68,.13,1.3)]:
        t = clock(.33)
        weave = (1 + .45*np.sin(2*np.pi*(43*t+90*t*t))) * noise(t,rng,[550,5000])
        lay(track,at,amp*weave*np.sin(np.pi*t/.33)**2*np.exp(-5*rate*t))
    for at, amp, ratio in [(.40,.53,1),(.449,.28,1.18),(.524,.16,.84),(.887,.19,1.02)]:
        t = clock(.36)
        hit = .25*noise(t,rng,[1700,8500])*np.exp(-t/.005)
        for f, strength, decay in [(1080,.70,.041),(2588,.43,.025),(3687,.28,.060),(6070,.15,.021)]:
            hit += strength*np.sin(2*np.pi*f*ratio*t)*np.exp(-t/decay)
        lay(track,at,amp*hit*attack(t,.0008))
    return track

def door(rng):
    track = np.zeros(len(clock(1.22)))
    t = clock(.73)
    phase = 2*np.pi*(139*t - 38*t*t)
    slide = .14*noise(t,rng,[420,2900]) + .12*np.sin(phase) + .035*np.sin(4*phase)
    lay(track,0,slide*np.sin(np.pi*t/.73)**.60)
    for at, amp, freq in [(.622,.34,165),(.715,.83,90),(.795,.33,194),(.854,.12,278)]:
        t = clock(.3)
        thud = np.sin(2*np.pi*freq*t+2*(1-np.exp(-t/.013)))*np.exp(-t/.046)
        bolt = .38*noise(t,rng,[670,6800])*np.exp(-t/.011)
        lay(track,at,amp*(thud+bolt)*attack(t,.0013))
    return track

def wheels(rng):
    t = clock(6)
    # Quiet traction pickup, pitch spreading into the first rail joints.
    phase = 2*np.pi*(46*t + 3.0*t*t + .22*np.sin(2*np.pi*.54*t))
    engine = .22*np.sin(phase) + .12*np.sin(2*phase+.4) + .075*np.sin(3*phase)
    motor = .068*np.sin(2*np.pi*(176*t+28*t*t)) + .036*np.sin(2*np.pi*(249*t+21*t*t))
    uneven = .68 + .32*np.sin(2*np.pi*(.8*t+.20*t*t))**2
    grind = .12*noise(t,rng,[75,650])*uneven + .033*noise(t,rng,[1400,3600])
    out = (engine+motor+grind) * (1-np.exp(-t/.78))
    for at in [.36,1.40,2.29,3.01,3.60,4.12,4.58,4.99,5.37,5.73]:
        u=clock(.18)
        rail=(.15*np.sin(2*np.pi*150*u)*np.exp(-u/.046)+.09*noise(u,rng,[480,3300])*np.exp(-u/.018))*attack(u,.002)
        lay(out,at,rail)
        lay(out,at+.085,rail*.55)
    out *= np.clip((5.90-t)/.27,0,1)
    return out

def create_materials(directory):
    directory = Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    for i,(name,fn) in enumerate([("steps",footsteps),("buckle",buckle),("door",door),("wheels",wheels)]):
        dry = fn(np.random.default_rng(8159+i))
        limit = np.max(np.abs(dry))
        if limit > .95:
            dry *= .95/limit
        wavfile.write(directory/(name+".wav"),RATE,np.rint(dry*32767).astype("<i2"))

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description="重制四种原创单声道干声")
    p.add_argument("directory", type=Path)
    create_materials(p.parse_args().directory)
