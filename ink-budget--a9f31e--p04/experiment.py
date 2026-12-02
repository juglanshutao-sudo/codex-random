"""Paired deterministic trials. CSV empty fields mean mathematically undefined."""
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFont

from halftone import METHODS, binarize, box_mean, load_target, write_binary

PHOTO = Path(__file__).resolve().parent / 'assets' / 'grace_hopper.jpg'
WINDOWS = (3, 8, 17, 32)
TONES = (.12, .25, .37, .5, .73, .91)
ANGLES = (0, 30, 45, 90)


def csv_table(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, '.12g') if isinstance(v, (float, np.floating)) else v for k,v in row.items()})


def angular_power(ink):
    """Total variation between power and coefficient count in 8 undirected sectors."""
    diff = ink.astype(float) - ink.mean()
    if not np.any(diff):
        return None, None, [None]*8
    p = abs(np.fft.fft2(diff))**2
    ky, kx = np.meshgrid(np.fft.fftfreq(ink.shape[0]), np.fft.fftfreq(ink.shape[1]), indexing='ij')
    active = (kx != 0) | (ky != 0)
    sector = np.floor(np.mod(np.arctan2(ky[active], kx[active])+np.pi/16, np.pi) * 8/np.pi).astype(int) % 8
    mass = np.bincount(sector, weights=p[active], minlength=8) / p[active].sum()
    count = np.bincount(sector, minlength=8) / active.sum()
    return abs(mass-count).sum()/2, p[active].max()/p[active].sum(), list(mass)


def save_tone(path, field):
    Image.fromarray(np.rint((1-field)*255).astype('uint8')).save(path)


def make_plate(directory, data):
    width, height = 1008, 690
    paper, ink, accent = '#f5f2e9', '#20241e', '#945027'
    plate = Image.new('RGB', (width, height), paper)
    draw = ImageDraw.Draw(plate)
    def label(x, y, message, size=17, color=ink):
        draw.text((x,y), message, font=ImageFont.load_default(size=size), fill=color)
    label(22, 12, 'Ink Budget', 38)
    label(24, 62, 'Local coverage error on one photograph / 8 x 8 moving window', 20)
    names = ['source', *METHODS]
    for i, name in enumerate(names):
        x = 24+194*i
        with Image.open(directory/'images'/f'portrait-{name}.png') as pic:
            im = pic.convert('L')
            h = round(180*im.height/im.width)
            plate.paste(im.resize((180,h),Image.Resampling.NEAREST), (x,108))
        label(x, 327, name.title(), 18)
        if name != 'source':
            label(x, 355, f'RMSE {data[name]:.4f}', 16, accent)
    draw.line((24,398,980,398), fill=ink)
    label(24, 412, 'One pixel shifts the screen', 28)
    label(25, 456, 'The two binary patterns carry the same total ink. Their signed contrasts differ.', 18)
    for i, (name, title) in enumerate([('source','Target +0.4000'), ('x0-y0','Phase (0,0) +1.0000'), ('x1-y0','Phase (1,0) -0.1875')]):
        x = 25+i*325
        with Image.open(directory/'images'/f'checker-{name}.png') as pic:
            crop = pic.crop((0,0,32,16)).resize((256,128),Image.Resampling.NEAREST).convert('RGB')
            plate.paste(crop, (x,498))
        label(x,642,title,19)
    plate.save(directory/'plate.png')


def run(directory, size):
    images = directory/'images'
    images.mkdir()
    y, x = np.indices((size, size))
    photo = load_target(PHOTO, width=size)
    scenarios = {'portrait': photo, 'ramp': x/(size-1)}
    for tone in TONES:
        scenarios[f'flat-{round(tone*100):02d}'] = np.full((size,size), tone)
    distances = {}
    for angle in ANGLES:
        # Sum integer coordinates before scaling so diagonal ties remain exact.
        if angle == 45:
            d = (x + y - (size - 1)) / np.sqrt(2)
        elif angle == 90:
            d = y - (size - 1) / 2
        else:
            theta = np.deg2rad(angle)
            d = np.cos(theta) * (x - (size - 1) / 2) + np.sin(theta) * (y - (size - 1) / 2)
        key = f'edge-{angle:02d}'
        distances[key] = d
        scenarios[key] = np.where(d>=0, .7, .2)
    density, spectra, profiles, phase_rows = [], [], [], []
    errors = {}
    for name, target in scenarios.items():
        save_tone(images/f'{name}-source.png', target)
        for method in METHODS:
            binary = binarize(target, method)
            write_binary(images/f'{name}-{method}.png',binary)
            delta = binary - target
            for k in WINDOWS:
                local = box_mean(delta,k)
                rms = np.sqrt(np.mean(local**2))
                density.append(dict(scene=name,method=method,window_px=k,windows=local.size,
                                    source_mean=target.mean(),ink_mean=binary.mean(),bias=delta.mean(),rmse=rms))
                if name=='portrait' and k==8:
                    errors[method]=rms
            if name.startswith('flat-'):
                tv, peak, power = angular_power(binary)
                row = dict(scene=name,method=method,angular_tv=tv,peak_share=peak)
                row.update({f'sector_{i}_power': v for i,v in enumerate(power)})
                spectra.append(row)
            if name in distances:
                d = distances[name]
                valid = (x>=8)&(x<size-8)&(y>=8)&(y<size-8)
                for lo in range(-8,8):
                    mask = valid & (d>=lo) & (d<lo+1)
                    n = mask.sum()
                    if n:
                        profiles.append(dict(scene=name,method=method,normal_bin_lo_px=lo,pixels=n,
                                             target=target[mask].mean(),ink=binary[mask].mean(),bias=delta[mask].mean()))
    high = (x+y)%2 == 0
    checker = np.where(high,.7,.3)
    save_tone(images/'checker-source.png', checker)
    for dy in range(8):
        for dx in range(8):
            bits = binarize(checker,'bayer',(dx,dy))
            hi, lo = bits[high].mean(), bits[~high].mean()
            phase_rows.append(dict(x_phase=dx,y_phase=dy,ink_mean=bits.mean(),high_ink=hi,low_ink=lo,contrast=hi-lo))
            if dy==0 and dx in (0,1):
                write_binary(images/f'checker-x{dx}-y{dy}.png', bits)
    for filename, rows in [('density',density),('spectra',spectra),('edge_profiles',profiles),('phase',phase_rows)]:
        csv_table(directory/f'{filename}.csv',rows)
    make_plate(directory, errors)
    metadata=dict(size=size, photo_width=photo.shape[1], photo_height=photo.shape[0], windows=list(WINDOWS),
                  tones=list(TONES), edge_normal_degrees=list(ANGLES), photo_sha256=hashlib.sha256(PHOTO.read_bytes()).hexdigest(),
                  runtime=dict(python=platform.python_version(), numpy=np.__version__, pillow=PIL.__version__))
    (directory/'run.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
