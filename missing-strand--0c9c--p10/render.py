"""Render a score on one integer PCM lattice. No sampled assets are used."""
import argparse, csv, json, subprocess, wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent
SCORE = json.loads((ROOT/'score.json').read_text())
SR = SCORE['sample_rate']
LENGTH = SCORE['chapter_seconds']
JOIN = round(.004*SR)
SKIRT = round(.024*SR)

def interp(t, points):
    x, y = np.array(points).T
    return np.interp(t, x, y)

def compose(c):
    t = np.arange(SR*LENGTH)/SR
    # Hold most notes, reserving the end of each segment for its portamento.
    line = c['line']
    controls = [line[0]]
    for (a, p), (b, q) in zip(line,line[1:]):
        glide = (b-a if c['voice']=='reed' else min(.16 if c['voice']=='bow' else .26,b-a))
        if b-glide > a+.0001:
            controls.append([b-glide,p])
        controls.append([b,q])
    freq = 440*2**((interp(t,controls)-69)/12)
    vibrato = {'bow':.0021,'reed':.0011,'viol':.0034}[c['voice']]
    phase = 2*np.pi*np.cumsum(freq*(1+vibrato*np.sin(2*np.pi*4.7*t+.25*np.sin(1.2*t))))/SR
    partials = {'bow':[1,.18,.08,.035], 'reed':[1,.065,.26,.04,.105],
                'viol':[1,.43,.18,.10,.045,.025]}[c['voice']]
    tone = sum(a*(1+.09*np.sin(t*(.72+.23*k)+k))*np.sin(phase*k+.37*k)
               for k,a in enumerate(partials,1))
    return .095*tone*interp(t,c['breath']), freq

def band(x, lo, hi):
    return sosfilt(butter(3, [lo, hi], btype='bandpass', fs=SR, output='sos'),x)

def masker(n, rng, low, high, color):
    # Extra leading samples let the filters settle before the envelope opens.
    raw = rng.normal(0,1,n+2048)
    narrow = band(raw,.82*low,1.19*high)[2048:]
    broad = band(raw,130,{'bow':1800,'reed':2400,'viol':1450}[color])[2048:]
    noise = .80*narrow/np.std(narrow)+.42*broad/np.std(broad)
    # Bound noise crests without clipping the separately rendered stems.
    noise = np.tanh(noise/1.8)
    return noise/np.sqrt(np.mean(noise**2))

def write_wav(path, x):
    with wave.open(str(path),'wb') as stream:
        stream.setparams((1,2,SR,0,'NONE','not compressed'))
        stream.writeframes(x.astype('<i2').tobytes())

def integer(x):
    samples = np.rint(32768*x).astype(np.int32)
    if np.max(np.abs(samples))>=32767:
        raise ValueError('Insufficient peak headroom')
    return samples

def render(dest):
    dest.mkdir(parents=True,exist_ok=True)
    dry_parts, cut_parts, mask_parts, ledger = [],[],[],[]
    rng = np.random.default_rng(SCORE['seed'])
    for i,c in enumerate(SCORE['chapters']):
        dry, freq = compose(c)
        # Only retained spans enter the zero-initialized target track.
        cut, noise, pos = np.zeros_like(dry), np.zeros_like(dry), 0
        for j,(a,b) in enumerate(c['holes']):
            a,b = round(a*SR),round(b*SR)
            cut[pos:a] = dry[pos:a]
            pos = b
            left,right = a-SKIRT,b+SKIRT
            core = freq[a:b]
            s = masker(right-left,rng,core.min(),core.max(),c['voice'])
            ramp = np.sin(np.linspace(0,np.pi/2,SKIRT))**2
            s[:SKIRT] *= ramp
            s[-SKIRT:] *= ramp[::-1]
            level = np.sqrt(np.mean(dry[a:b]**2))*2.5
            noise[left:right] = level*s
            offset=i*SR*LENGTH
            ledger.append(dict(id=f"{i+1}.{j+1}",chapter=c['name'],first=offset+a,
                               stop=offset+b,noise_first=offset+left,noise_stop=offset+right,
                               hz_low=round(core.min(),1),hz_high=round(core.max(),1)))
        cut[pos:] = dry[pos:]
        # The 4 ms shoulders are outside the empty interval and under noise.
        shoulder = np.cos(np.linspace(0,np.pi/2,JOIN))**2
        for a,b in c['holes']:
            a,b = round(a*SR), round(b*SR)
            cut[a-JOIN:a] *= shoulder
            cut[b:b+JOIN] *= shoulder[::-1]
        dry_parts.append(dry); cut_parts.append(cut); mask_parts.append(noise)
    dry,cut,mask = [integer(np.concatenate(p)) for p in (dry_parts,cut_parts,mask_parts)]
    tracks = {'01-missing-strand':cut+mask,'02-unbroken':dry,'03-silent-gaps':cut,
              '04-mask':mask}
    for name, signal in tracks.items():
        if np.max(np.abs(signal))>=32767:
            raise ValueError(f'Clipping in {name}')
        write_wav(dest/(name+'.wav'),signal)
    with (dest/'events.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=ledger[0].keys(),lineterminator='\n')
        writer.writeheader(); writer.writerows(ledger)
    print(f"{len(ledger)} excisions, {len(cut)} frames at {SR} Hz; output {dest}")

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'release')
    render(parser.parse_args().out)
