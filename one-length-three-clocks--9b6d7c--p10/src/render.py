"""Synthesize the finished master, then cut the two time studies from its PCM."""
import csv
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt
from score import RATE, ROOT, bpm, read_score

TAU = 2*np.pi
RNG = np.random.default_rng(91208)

def noise(t, low, high):
    sos = butter(2, [low, high], 'bandpass', fs=RATE, output='sos')
    return sosfilt(sos, RNG.normal(size=t.size))

def mode(t, hz, decay):
    return np.sin(TAU*hz*t)*np.exp(-t/decay)

def synth(hit):
    lane = hit.lane
    pitch = RNG.uniform(.971,1.028)
    t = np.arange(int(RATE*(1.0 if hit.mark=='!' else [.28,.31,.50][lane])))/RATE
    if hit.mark=='!':
        wood = sum(a*mode(t,hz,tail) for hz,a,tail in [(62,.55,.24),(135,.8,.10),(231,.4,.14),(410,.3,.07),(802,.18,.04)])
        v = wood + .92*noise(t,700,5700)*np.exp(-t/.04)
        # A board rebounds from the frame after the low initial blow.
        delay = round(.041*RATE)
        v[delay:] += .33*wood[:-delay]
    elif lane==0:
        swing = noise(t,2000,8900)*np.exp(-t/.016)
        click = .45*mode(t,2870*pitch,.009)+.20*mode(t,5710*pitch,.008)
        v = swing*.92+click
        # A second edge meets the blade several milliseconds after the hinge.
        delay = round(RNG.uniform(.017,.031)*RATE)
        v[delay:] += (.48*swing+.65*click)[:-delay]
        v += .18*noise(t,2800,7400)*np.exp(-t/.049)
    elif lane==1:
        # Pitched wooden slat and two higher modes, with a tiny hinge return.
        wood = mode(t,590*pitch,.044)+.48*mode(t,1390*pitch,.031)+.24*mode(t,2490*pitch,.017)
        v = wood+.8*noise(t,640,4000)*np.exp(-t/.007)
        delay = round(.022*RATE)
        v[delay:] += .15*wood[:-delay]
    else:
        v = .88*np.sin(TAU*(77*pitch*t+3.1*(1-np.exp(-t/.031))))*np.exp(-t/.094)
        v += .37*mode(t,188*pitch,.059)+.25*mode(t,432*pitch,.029)
        v += .59*noise(t,500,2700)*np.exp(-t/.016)
    v *= np.minimum(1,t/.0008)
    return v

def save(path, pcm):
    with wave.open(str(path), 'wb') as f:
        f.setparams((pcm.shape[1],2,RATE,0,'NONE','raw'))
        f.writeframes(pcm.astype('<i2').tobytes())

def mix_score(focus=None, window=(0, 120)):
    """Render a performance and optionally retain one part in a requested interval."""
    RNG.bit_generator.state = np.random.PCG64(91208).state
    left_bound, right_bound = (int(t * RATE) for t in window)
    voice = None if focus is None else np.zeros((right_bound-left_bound, 2))
    mix = np.zeros((120*RATE,2), dtype=np.float64)
    rows = []
    for bar in read_score():
        for h in bar:
            x = synth(h)
            tone = [0.65,0.40,0.83][h.lane]
            accent = {'+':1.22, '':.82, '.':.45, '!':1.06}[h.mark]
            curve = np.interp(h.frame/RATE, [0,18,27,38,42,51,62,69,79,84,90,101,114,119.25], [.78,.9,.70,.91,1.00,.88,.74,.88,1.15,.88,.97,.86,.68,1.03])
            angle = [.28,.71,.49][h.lane]*np.pi/2
            x *= tone*accent*curve
            left, right = np.cos(angle),np.sin(angle)
            for delay, amplitude, lr in [(0,1,(left,right)),(.013,.13,(right,left)),(.031,.066,(left,right)),(.057,.033,(right,left))]:
                idx = h.frame+round(delay*RATE)
                length = min(len(x),len(mix)-idx)
                signal = amplitude*x[:length,None]*lr
                mix[idx:idx+length] += signal
                if h.lane == focus:
                    lo, hi = max(idx,left_bound), min(idx+length,right_bound)
                    if lo < hi:
                        voice[lo-left_bound:hi-left_bound] += signal[lo-idx:hi-idx]
            rows.append([h.bar,bpm(h.bar),h.lane,h.tick,h.mark or 'x',h.frame])
    tail = round(RATE*.16)
    mix[-tail:] *= np.linspace(1,0,tail)[:,None]
    gain = 29190/np.abs(mix).max()
    pcm = np.rint(mix*gain).astype('<i2')
    if focus is not None:
        # Match the master fade if the practice range includes the board closure.
        begin = max(left_bound,len(mix)-tail)
        if right_bound > begin:
            fade = np.linspace(1,0,tail)[begin-(len(mix)-tail):right_bound-(len(mix)-tail)]
            voice[begin-left_bound:] *= fade[:,None]
        voice = np.rint(voice*gain).astype('<i2')
    return pcm, voice, rows

def render():
    audio = ROOT/'audio'
    audio.mkdir(exist_ok=True)
    pcm, _, rows = mix_score()
    save(audio/'01-one-length.wav',pcm)
    with (ROOT/'evidence/events.csv').open('w') as f:
        w = csv.writer(f)
        w.writerow(['bar','bpm','lane','tick','stroke','frame'])
        w.writerows(rows)
    for label, start, old, new in [('02-lend',36,.75,.50),('03-return',84,.50,.75)]:
        clip = pcm[start*RATE:(start+12)*RATE]
        save(audio/(label+'.wav'),clip)
        # Identical excerpt twice, once for each internal count; pitched taps sit on the right.
        passes = []
        for beat in (old,new):
            layer = clip.astype(float)*.72
            t = np.arange(round(.047*RATE))/RATE
            cue = 6500*(np.sin(TAU*1710*t)+.36*np.sin(TAU*2460*t))*np.exp(-t/.012)
            for offset in np.arange(0,12,beat):
                idx = round(offset*RATE)
                layer[idx:idx+len(t)] += cue[:,None]*[.24,1]
            passes.append(np.rint(layer).astype('<i2'))
        save(audio/(label+'-count.wav'),np.vstack([passes[0],np.zeros((RATE,2)),passes[1]]))
if __name__=='__main__':
    render()
