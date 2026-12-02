"""Discardable feasibility fixtures. No production implementation or project scaffolding."""
import io
import itertools
import json
import math
import wave
from pathlib import Path

import fitz
import numpy as np
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).parent


def spectrum_cycle():
    # Two octave-equivalent phase positions; finite oscillator bank makes an edge error.
    octaves = np.arange(-6, 7)
    def spectrum(phase):
        bins = {}
        for k in octaves + phase:
            bins[float(320 * 2.0 ** k)] = math.exp(-0.5 * (k / 1.25) ** 2)
        return bins
    first, last = spectrum(0), spectrum(1)
    mismatch = max(abs(first.get(f, 0) - last.get(f, 0)) for f in first.keys() | last.keys())
    # Actual short rendered signal with a continuous chirp; 80–5120 Hz bank at start.
    sr, duration = 16000, 3
    t = np.arange(sr * duration) / sr
    phase = t / duration
    audio = np.zeros_like(t)
    for k in range(-3, 4):
        log_frequency = k + phase
        weight = np.exp(-.5 * (log_frequency / 1.10)**2)
        cycles = 320 * 2.0**k * duration * np.expm1(math.log(2)*phase)/math.log(2)
        audio += weight*np.sin(2*math.pi*cycles)
    audio *= np.sin(np.minimum(1,np.minimum(t,(duration-1/sr)-t)/.04)*math.pi/2)**2
    audio *= .62/np.max(abs(audio))
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as f:
        f.setparams((1,2,sr,0,'NONE','not compressed'))
        f.writeframes(np.int16(audio*32767).tobytes())
    (HERE/'probe-chirp.wav').write_bytes(buf.getvalue())
    return {'octave_boundary_max_amplitude_difference': round(mismatch,8),'wav_seconds':duration,'sample_rate':sr,'peak':round(float(max(abs(audio))),4),'rms':round(float(np.sqrt(np.mean(audio**2))),4)}


def isolation():
    n, w, width = 4, 6, 720
    x = np.arange(width)
    phase = (x//w)%n
    errors = {}
    for shift in (0,1,2,3):
        visible = ((x-shift)%(n*w)) < w
        errors[f'offset_{shift}px'] = round(float((phase[visible]!=0).mean()),4)
    for scale in (1.0,1.002,1.01):
        visible = (x/scale)%(n*w) < w
        errors[f'scale_{scale}'] = round(float((phase[visible]!=0).mean()),4)
    return errors


def harvest():
    # Fixed canopy, fixed plot counts. Enumerate placement and compare seasonal returns.
    canopy = (1,1)
    empty = set(itertools.product(range(3),repeat=2))-{canopy}
    scores=set()
    for fruit in empty:
        for fern in empty-{fruit}:
            yields = []
            for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
                shade=(canopy[0]+dx,canopy[1]+dy)
                yields.append((int(shade!=fruit),int(shade==fern)))
            scores.add(tuple(sum(s) for s in zip(*yields)))
    return {'ordered_two_plot_layouts':56,'annual_sun_shade_outcomes':sorted(scores),'limit':'not a balanced playable game; a single static canopy only'}


def folio():
    # Create an actual three-sheet duplex placement proof and extract orientation by page.
    path = HERE/'probe-folio.pdf'
    W,H=landscape(A4)
    c=Canvas(str(path),pagesize=(W,H),invariant=1)
    sides=[]
    for k in range(3):
        sides.extend([(12-2*k,1+2*k),(2+2*k,11-2*k)])
    for side in sides:
        for right, number in enumerate(side):
            c.saveState()
            c.translate((right+.5)*W/2,H/2)
            if number>=7:
                c.rotate(180)
            c.drawCentredString(0,0,str(number))
            c.restoreState()
        c.showPage()
    c.save()
    labels=[]
    with fitz.open(path) as doc:
        for page in doc:
            parts=[(line['spans'][0]['text'],round(line['dir'][0])) for block in page.get_text('dict')['blocks'] for line in block['lines']]
            labels.append(parts)
    assert sorted(int(num) for page in labels for num,_ in page)==list(range(1,13))
    assert all(direction==(1 if int(num)<=6 else -1) for page in labels for num,direction in page)
    return {'sheets':3,'sides':sides,'text_directions_extracted_from_pdf':labels}


def geneva():
    observations={}
    for slots in (3,4,5,6,8):
        ratio=math.sin(math.pi/slots)
        limit=math.acos(ratio)
        def angle(theta):
            return math.atan2(ratio*math.sin(theta),1-ratio*math.cos(theta))
        eps=1e-6
        observations[slots]={'step_deg':round(math.degrees(angle(limit)-angle(-limit)),5),'endpoint_speed':round((angle(limit)-angle(limit-eps))/eps,7),'dwell_fraction':round(1-limit/math.pi,4)}
    return observations


if __name__=='__main__':
    print(json.dumps({name:fn() for name,fn in [('P09',spectrum_cycle),('P10',isolation),('P11',harvest),('P12',folio),('ALT',geneva)]},indent=2))
