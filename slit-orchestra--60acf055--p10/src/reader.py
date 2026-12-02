"""Read the pixels of a lossless optical plate and produce mono PCM."""
import wave
from pathlib import Path
import numpy as np
from PIL import Image

RATE = 8000
LANE = 96

def read_plate(path):
    with Image.open(path) as image:
        if image.mode in ('LA','RGBA') and image.getchannel('A').getextrema() != (255,255):
            raise ValueError(f'{path}: flatten transparency before decoding')
        if image.mode not in ('1','L','LA','RGB','RGBA'):
            raise ValueError(f'{path}: use an opaque grayscale or RGB image')
        if image.height != RATE or image.width % LANE or not 1 <= image.width//LANE <= 60:
            raise ValueError(f'{path}: expected height {RATE}, width 96 × 1…60 seconds')
        return np.array(image.convert('L'))

def exposure(plate):
    return np.concatenate([strip.mean(axis=1) / 255 for strip in np.hsplit(plate,plate.shape[1]//LANE)])

def box(signal, width):
    pad = width//2
    sums = np.cumsum(np.pad(signal, (pad+1,pad), mode='edge'),dtype='float64')
    return (sums[width:]-sums[:-width])/width

def scan(paths, slit=3):
    if not 1 <= slit <= 201 or slit % 2 == 0:
        raise ValueError('slit must be an odd integer from 1 to 201 rows')
    light = np.concatenate([exposure(read_plate(path)) for path in paths])
    focused = box(light,slit)
    # Fixed local DC removal keeps edits independent outside a finite pixel margin.
    signal = (focused-box(focused,401))*1.8
    return np.rint(np.clip(signal,-1,1)*32767).astype('<i2')

def write_wav(path, samples):
    with wave.open(str(path),'wb') as audio:
        audio.setparams((1,2,RATE,len(samples),'NONE','not compressed'))
        audio.writeframes(samples.tobytes())

def edit(source, target, start, stop, operation):
    if Path(source).resolve() == Path(target).resolve() or Path(target).exists():
        raise ValueError('choose a new output filename to preserve the source')
    plate = read_plate(source)
    duration = plate.shape[1]//LANE
    if not 0 <= start < stop <= duration:
        raise ValueError(f'edit interval must lie inside 0…{duration} s')
    rows = np.concatenate(np.hsplit(plate,duration))
    a,b = round(start*RATE),round(stop*RATE)
    if b <= a:
        raise ValueError('edit is shorter than one row')
    if operation == 'mute':
        rows[a:b] = 128
    elif operation == 'widen':
        # Grow clear regions one pixel on either side, repeat five times.
        for _ in range(5):
            window = np.pad(rows[a:b],((0,0),(1,1)),mode='edge')
            rows[a:b] = np.maximum.reduce([window[:,i:i+LANE] for i in range(3)])
    elif operation == 'comb':
        rows[a:b] = np.where(np.arange(b-a)[:,None] % 32 < 16,255,0)
    Image.fromarray(np.concatenate(np.split(rows,duration),axis=1)).save(target,format='PNG')
