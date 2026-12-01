"""Learn source dictionaries from labeled solo WAVs, then separate a mono mix."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

import numpy as np
from scipy.io import wavfile

from frame_table import canonical_copy, columns
from audio_io import FFT, HOP, digest, invert, read_wav, transform, write_json

EPS = 1e-12
LABEL = re.compile(r'[\w][\w-]{0,39}', re.UNICODE)
RESERVED = {'con','prn','aux','nul',*(f'com{i}' for i in range(1,10)),*(f'lpt{i}' for i in range(1,10))}
VERSION = 1


def validate_names(names):
    if not 2 <= len(names) <= 8 or len(set(n.casefold() for n in names)) != len(names):
        raise ValueError('need 2..8 distinct source names')
    if any(not LABEL.fullmatch(n) or n.lower() in RESERVED for n in names):
        raise ValueError('source names must be 1..40 letters, digits, underscores or hyphens')


def norm_columns(w):
    return np.maximum(np.linalg.norm(w, axis=0), EPS)


def learn_atoms(x, rank):
    # Initialize from diverse observed spectral shapes before alternating W and H updates.
    magnitude = np.linalg.norm(x, axis=0)
    if magnitude.max() <= EPS:
        raise ValueError('silent training example')
    x = x[:, magnitude >= .015 * magnitude.max()]
    if x.shape[1] < rank:
        raise ValueError('too few active frames in training WAV for requested rank')
    unit = x / norm_columns(x)
    chosen = [int(np.argmax(np.linalg.norm(x,axis=0)))]
    distance = np.ones(x.shape[1])
    for _ in range(1,rank):
        distance = np.minimum(distance, 1 - unit[:,chosen[-1]] @ unit)
        chosen.append(int(np.argmax(distance)))
    w = unit[:, chosen].copy() + 1e-7
    h = np.maximum(w.T @ x, EPS)
    for _ in range(40):
        h *= (w.T @ x) / np.maximum((w.T @ w) @ h, EPS)
        w *= (x @ h.T) / np.maximum(w @ (h @ h.T), EPS)
        scale = norm_columns(w)
        w /= scale
        h *= scale[:,None]
    residual = np.linalg.norm(x - w @ h) / np.linalg.norm(x)
    return w, float(residual), x.shape[1]


def train(training, target, rank=2):
    if not 1 <= rank <= 4:
        raise ValueError('rank per example must be 1..4')
    if target.exists():
        raise ValueError('model destination exists')
    folders = sorted(p for p in training.iterdir() if p.is_dir())
    names = [p.name for p in folders]
    validate_names(names)
    bank, owner, inputs = [], [], []
    rate = None
    for j, folder in enumerate(folders):
        paths = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == '.wav')
        if not 1 <= len(paths) <= 16:
            raise ValueError(f'{folder.name}: expected 1..16 training WAVs')
        for path in paths:
            rate, y = read_wav(path,rate)
            w, err, frames = learn_atoms(abs(transform(y)),rank)
            bank.append(w)
            owner.extend([j] * rank)
            inputs.append({'file':str(path.relative_to(training)), 'sha256':digest(path),
                           'samples':len(y),'active_frames':frames,'relative_fit_error':err})
    meta = {'format':VERSION,'rate':rate,'fft':FFT,'hop':HOP,'names':names,
            'rank_per_wav':rank,'training_iterations':40,'training':inputs}
    buf = io.BytesIO()
    np.savez_compressed(buf, W=np.column_stack(bank), owner=np.array(owner), meta=json.dumps(meta))
    target.parent.mkdir(parents=True,exist_ok=True)
    # Link a fully-written same-filesystem file; concurrent callers cannot overwrite a model.
    with tempfile.NamedTemporaryFile(dir=target.parent) as f:
        f.write(buf.getvalue())
        f.flush()
        os.link(f.name,target)
    return meta


def load_model(path):
    with np.load(path,allow_pickle=False) as data:
        meta = json.loads(str(data['meta']))
        w = data['W']
        owner = data['owner']
    names = meta['names']
    validate_names(names)
    if (meta['format'] != VERSION or meta['fft'] != FFT or meta['hop'] != HOP
            or not isinstance(meta['rate'],int) or not 8000 <= meta['rate'] <= 96000):
        raise ValueError('unsupported model or sample rate')
    if (w.ndim != 2 or w.shape[0] != FFT//2+1 or not 2 <= w.shape[1] <= 512
            or owner.shape != (w.shape[1],) or owner.dtype.kind not in 'iu'
            or set(owner.tolist()) != set(range(len(names)))
            or w.dtype.kind != 'f' or not np.isfinite(w).all() or np.min(w) < 0
            or not np.allclose(np.linalg.norm(w,axis=0),1,atol=1e-6)):
        raise ValueError('invalid dictionary dimensions, normalization or source assignments')
    return meta, w, owner


def estimate(w, x, iterations):
    # Starting identical columns symmetrically is important for the duplicate-label experiment.
    projection = w.T @ x
    gram = w.T @ w
    h = np.ones_like(projection)
    for _ in range(iterations):
        h *= projection / np.maximum(gram @ h, EPS)
    return h


def split(meta, w, owner, y, iterations):
    if not 1 <= iterations <= 500:
        raise ValueError('iterations must be 1..500')
    spec = transform(y)
    x = np.abs(spec)
    h = estimate(w,x,iterations)
    names = meta['names']
    power = np.stack([(w[:,owner==j] @ h[owner==j]) ** 2 for j in range(len(names))])
    total = power.sum(axis=0)
    masks = np.divide(power,total,out=np.full_like(power,1/len(names)),where=total>0)
    mix_energy = x ** 2
    frame_energy = mix_energy.sum(axis=0)
    ambiguous = (masks.max(axis=0) <= .60) * mix_energy
    energy = float(frame_energy.sum())
    shares = (masks * mix_energy).sum(axis=1)
    tracks = {name:invert(mask*spec,len(y)).astype('f4') for name,mask in zip(names,masks)}
    residual_energy = ((x - w @ h) ** 2).sum(axis=0)
    residual_fraction = np.divide(residual_energy,frame_energy,out=np.zeros_like(frame_energy),
                                  where=frame_energy>0)
    gram = w.T @ w
    report = {'rate':meta['rate'],'samples':len(y),'iterations':iterations,
              'names':names,'frames':len(frame_energy),
              'mix_peak_fs':float(np.max(abs(y))),
              'wave_sum_max_abs_error':float(np.max(abs(y-sum(v.astype(float) for v in tracks.values())))),
              'relative_magnitude_fit_error':float(np.sqrt(residual_energy.sum())/max(np.sqrt(energy),EPS)),
              'ambiguous_energy_fraction':float(np.clip(ambiguous.sum()/energy,0,1)) if energy else None,
              'max_cross_source_atom_cosine':float(np.max(gram[owner[:,None]!=owner])),
              'tracks':{name:{'rms_fs':float(np.sqrt(np.mean(v.astype(float)**2))),
                              'peak_fs':float(np.max(abs(v))),
                              'mask_energy_share':float(shares[j].sum()/energy) if energy else None}
                        for j,(name,v) in enumerate(tracks.items())}}
    ambiguous_fraction = np.divide(ambiguous.sum(axis=0),frame_energy,
                                   out=np.zeros_like(frame_energy),where=frame_energy>0)
    frame_shares = np.divide(shares,frame_energy,out=np.zeros_like(shares),where=frame_energy>0)
    return tracks, report, h, frame_energy, ambiguous_fraction, residual_fraction, frame_shares


def separate(model, mix, out, iterations=60):
    if out.exists() or out.is_symlink():
        raise ValueError('output directory already exists')
    meta, w, owner = load_model(model)
    rate, y = read_wav(mix,meta['rate'])
    tracks, report, h, energy, ambiguity, residual, shares = split(meta,w,owner,y,iterations)
    report['input_sha256'] = digest(mix)
    report['model_sha256'] = digest(model)
    report['frame_table_version'] = 3
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        stage = Path(t)/'export'
        stage.mkdir()
        for name, track in tracks.items():
            wavfile.write(stage/f'{name}.wav',rate,track)
        np.savez_compressed(stage/'activations.npz',H=h,source_index=owner,hop=HOP,rate=rate)
        with (stage/'frames.csv').open('w',newline='') as f:
            writer = csv.writer(f)
            writer.writerow(columns(tracks))
            for j,value in enumerate(energy):
                writer.writerow([f'{j*HOP/rate:.6f}',value,ambiguity[j],residual[j],*shares[:,j]])
        write_json(stage/'report.json',report)
        stage.rename(out)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest='cmd',required=True)
    tr = cmds.add_parser('train',help='learn one dictionary per labeled folder')
    tr.add_argument('training',type=Path)
    tr.add_argument('model',type=Path)
    tr.add_argument('--rank',type=int,default=2)
    sp = cmds.add_parser('separate',help='estimate activations and export WAV stems')
    sp.add_argument('model',type=Path)
    sp.add_argument('mix',type=Path)
    sp.add_argument('output',type=Path)
    sp.add_argument('--iterations',type=int,default=60)
    info = cmds.add_parser('inspect',help='show training hashes, rate and model provenance')
    info.add_argument('model',type=Path)
    frames = cmds.add_parser('frames',help='read a V1 or newer export into a new namespaced CSV')
    frames.add_argument('export',type=Path)
    frames.add_argument('csv',type=Path)
    a = p.parse_args()
    try:
        if a.cmd == 'train':
            result = train(a.training,a.model,a.rank)
        elif a.cmd == 'separate':
            result = separate(a.model,a.mix,a.output,a.iterations)
        elif a.cmd == 'frames':
            result = canonical_copy(a.export,a.csv)
        else:
            result, _, _ = load_model(a.model)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError, TypeError, OSError, EOFError, KeyError, zipfile.BadZipFile) as e:
        p.exit(2,f'error: {e}\n')


if __name__ == '__main__':
    main()
