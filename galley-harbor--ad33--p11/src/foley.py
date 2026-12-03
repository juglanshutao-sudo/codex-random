"""Original deterministic 48 kHz synthesis. All oscillators, noise and envelopes live here."""
import hashlib
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

RATE = 48000
TAU = 2 * np.pi


def clock(seconds):
    return np.arange(round(seconds * RATE), dtype=np.float64) / RATE


def rng(key):
    seed = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little")
    return np.random.default_rng(seed)


def noise(t, r, low, high):
    sos = butter(2, [low, high], fs=RATE, btype="bandpass", output="sos")
    signal = sosfilt(sos, r.normal(0, 1, len(t)))
    return signal / max(0.01, np.sqrt(np.mean(signal ** 2)))


def fade(t, attack, release):
    return np.sin(np.pi / 2 * np.clip(t / attack, 0, 1)) ** 2 * np.sin(
        np.pi / 2 * np.clip((t[-1] - t) / release, 0, 1)) ** 2


def add(target, at, signal, gain=1):
    pos = round(at * RATE)
    count = min(len(signal), len(target) - pos)
    if count > 0:
        target[pos:pos + count] += signal[:count] * gain


def ring(t, modes):
    return sum(a * np.exp(-t / decay) * np.sin(TAU * hz * t)
               for hz, decay, a in modes)


def hit(hz, duration, material, key):
    t = clock(duration)
    r = rng(key)
    if material == "wood":
        modes = [(hz, .042, 1), (hz * 2.18, .023, .54), (hz * 3.23, .014, .3)]
    elif material == "iron":
        modes = [(hz, .35, .8), (hz * 1.43, .22, .6), (hz * 2.76, .45, .3),
                 (hz * 3.77, .17, .18), (hz * 6.15, .04, .1)]
    else:
        modes = [(hz, .51, .68), (hz * 1.006, .41, .48), (hz * 2.71, .22, .36),
                 (hz * 3.87, .14, .16)]
    return (ring(t, modes) + .32 * noise(t, r, 350, 6500) * np.exp(-t / .01)) * fade(t, .001, .03)


def normalize(signal, level):
    return signal * level / max(np.max(np.abs(signal)), .0001)


def make_anchors():
    r = rng("six dry objects / first cast")
    t = clock(2.38)
    grains = np.zeros_like(t)
    for at, width, strength in [(0,.29,.64),(.25,.17,.44),(.62,.53,1),(1.30,.78,.75),(2.08,.18,.31)]:
        q = clock(width)
        phase = np.cumsum(43 + 12 * np.sin(TAU * q / width)) / RATE
        scratch = noise(q, r, 290, 3200) * (.26 + .74 * np.maximum(0,np.sin(TAU*phase))**2)
        add(grains, at, scratch * fade(q, .025, .055), strength)
    lid = np.zeros_like(clock(1.65))
    for at, pitch, strength in [(0,386,1),(.17,420,.38),(.31,434,.18)]:
        add(lid, at, hit(pitch,1.22,"iron",str(at)),strength)
    cloth = np.zeros_like(clock(2.04))
    for at, length, s in [(0,.64,1),(.9,.83,.79)]:
        q=clock(length)
        dull = noise(q,r,180,1700)
        fiber = noise(q,r,1500,4300)
        add(cloth,at,(dull + fiber * (.13 + .22*np.sin(np.pi*q/length))) * fade(q,.11,.23),s)
    wood = np.zeros_like(clock(1.21))
    for at,hz,s in [(0,452,.77),(.31,530,.42),(.73,391,1)]:
        add(wood,at,hit(hz,.32,"wood",str(at)),s)
    t = clock(2.98)
    sieve = noise(t,r,1600,7300) * (.31+.69*np.sin(np.pi*t/t[-1])**2)
    for _ in range(69):
        at=r.uniform(.17,2.34)
        add(sieve,at,hit(r.uniform(550,1800),.08,"wood",str(at)),r.uniform(.4,1.65))
    sieve *= fade(t,.18,.67)
    bowls=np.zeros_like(clock(2.38))
    add(bowls,0,hit(1118,1.78,"bowl","lip one"),.7)
    add(bowls,.39,hit(932,1.94,"bowl","lip two"),1.0)
    return {key:integer(normalize(v, vol)) for key,v,vol in [
        ("01-braid",grains,.46),("02-lid",lid,.42),("03-fold",cloth,.39),
        ("04-wood",wood,.46),("05-sieve",sieve,.43),("06-bowls",bowls,.4)]}


def integer(signal):
    return np.rint(signal * 32767).astype("<i2")


def write_wav(path, samples):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setparams((1 if samples.ndim==1 else samples.shape[1],2,RATE,0,"NONE",""))
        f.writeframes(samples.astype("<i2").tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as f:
        if f.getsampwidth()!=2 or f.getframerate()!=RATE or f.getcomptype()!="NONE":
            raise ValueError(f"expected 48 kHz 16-bit PCM: {path}")
        n=f.getnchannels()
        frames=f.getnframes()
        data=np.frombuffer(f.readframes(frames),dtype="<i2")
        if data.size!=frames*n:
            raise ValueError(f"truncated PCM: {path}")
        return data if n==1 else data.reshape(-1,n)


def sound(kind, seconds, key):
    """Generate a single background gesture. Key controls variation within its family."""
    t=clock(seconds)
    r=rng(key)
    variation=r.uniform(.94,1.06)
    if kind=="surf":
        water=noise(t,r,75,1150)
        froth=noise(t,r,1100,5400)
        swell=(.5-.5*np.cos(TAU*(t/(5.5*variation)+.045*np.sin(t*.44))))**1.8
        out=(.12+.76*swell)*water+.26*(swell**2)*froth
        return normalize(out*fade(t,1.6,1.7),1)
    if kind=="horn":
        hz=94*variation*(1-.016*np.exp(-t/.21)+.0019*np.sin(10*t))
        ph=TAU*np.cumsum(hz)/RATE
        out=sum(np.sin(k*ph)*a for k,a in [(1,1),(2,.46),(3,.53),(4,.13),(5,.12)])
        return normalize(out*fade(t,.25,.52),1)
    if kind=="gull":
        out=np.zeros_like(t)
        for i,at in enumerate([.02,.88,1.57]):
            q=clock(.67 if i==0 else .45)
            fq=variation*(970+660*np.sin(np.pi*(q/q[-1])**.64)-290*q/q[-1])
            phase=TAU*np.cumsum(fq)/RATE
            throat=(np.sin(phase)+.26*np.sin(2*phase)+.17*np.sin(3*phase))*(.86+.14*np.sin(81*q))
            add(out,at,throat*fade(q,.07,.19),1/(1+i*.28))
        return normalize(out,1)
    if kind in ("timber","chop","chain","spoon","steps"):
        out=np.zeros_like(t)
        schedules={"timber":(.72,158,"wood"),"chop":(.29,560,"wood"),
                   "chain":(.145,670,"iron"),"spoon":(.67,1210,"bowl"),"steps":(.66,116,"wood")}
        spacing,hz,mat=schedules[kind]
        at=.03
        n=0
        while at<seconds-.13:
            dur=.32 if mat=="wood" else .64
            add(out,at,hit(hz*r.uniform(.78,1.16),dur,mat,key+str(n)),r.uniform(.5,1))
            at+=spacing*r.uniform(.75,1.2)*(1.9 if n%5==3 else 1)
            n+=1
        return normalize(out*fade(t,.004,.065),1)
    if kind in ("kettle","fry","pour","burner","engine","room"):
        if kind=="kettle":
            fq=variation*(1550+420*np.linspace(0,1,len(t))+.9*np.sin(7.4*t))
            phase=TAU*np.cumsum(fq)/RATE
            out=.27*noise(t,r,1600,4700)+(.12+.7*(t/t[-1])**2)*np.sin(phase)
        elif kind=="pour":
            out=noise(t,r,520,4700)*(.8+.17*np.sin(t*8))
            for i in range(int(seconds*28)):
                at=r.uniform(0,seconds)
                q=clock(.042)
                bubble=np.sin(TAU*np.cumsum(r.uniform(530,1180)*(1+6*q))/RATE)*np.exp(-q/.009)
                add(out,at,bubble,r.uniform(.8,2.4))
        elif kind=="fry":
            out=.24*noise(t,r,1600,8100)
            for i in range(int(seconds*32)):
                at=r.uniform(0,seconds)
                q=clock(r.uniform(.004,.023))
                add(out,at,noise(q,r,600,7800)*np.exp(-q/(q[-1]*.19)),r.uniform(.3,2.1))
        elif kind=="burner":
            out=.6*noise(t,r,130,1100)+.24*noise(t,r,900,3500)
        elif kind=="engine":
            phase=TAU*np.cumsum(44*variation+.7*np.sin(t*.67))/RATE
            out=(.64*np.sin(phase)+.26*np.sin(phase*2)+.16*np.sin(phase*5))*(.76+.24*np.sin(t*TAU*4.85))+.12*noise(t,r,50,420)
        else:
            out=.65*noise(t,r,95,700)+.25*np.sin(TAU*49.7*t)
        return normalize(out*fade(t,min(.9,seconds*.18),min(1.3,seconds*.22)),1)
    raise ValueError(f"unknown gesture {kind}")
