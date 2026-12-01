"""Corpus-based audio mosaic. Offline, original samples only."""
import argparse
import csv
import hashlib
import json
import math
import os
import tempfile
from html import escape
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import resample_poly

BANDS = [0, 90, 160, 280, 450, 700, 1100, 1700, 2600, 4000, 6500, 10000, np.inf]
COLORS = ["#d99244", "#83acbd", "#d0b46b", "#a593c8", "#84ad8f", "#ce8c84"]


def read_sound(path):
    rate, raw = wavfile.read(path)
    if not len(raw) or not 4000 <= rate <= 192000:
        raise ValueError(f"{path}: expected nonempty 4–192 kHz WAV")
    if raw.dtype.kind == 'u':
        mid = (np.iinfo(raw.dtype).max + 1) / 2
        data = (raw.astype(float) - mid) / mid
    elif raw.dtype.kind == 'i':
        data = raw.astype(float) / (-float(np.iinfo(raw.dtype).min))
    elif raw.dtype.kind == 'f':
        data = raw.astype(float)
    else:
        raise ValueError(f"{path}: unsupported WAV encoding")
    if not np.isfinite(data).all() or np.max(np.abs(data)) > 1.001:
        raise ValueError(f"{path}: nonfinite or out-of-range samples")
    return rate, data.mean(axis=1) if data.ndim == 2 else data


def frames(x, starts, size):
    padded = np.pad(x, (0, size))
    return np.lib.stride_tricks.sliding_window_view(padded, size)[starts]


def describe(grains, rate):
    """Square-root band proportions, normalized log RMS and attack direction."""
    size = grains.shape[1]
    taper = np.hanning(size + 2)[1:-1]
    rms = np.sqrt(np.mean(grains**2, axis=1))
    power = np.abs(np.fft.rfft(grains * taper, axis=1))**2
    freq = np.fft.rfftfreq(size, 1/rate)
    sums = np.column_stack([power[:, (freq >= lo) & (freq < hi)].sum(axis=1)
                            for lo, hi in zip(BANDS, BANDS[1:])])
    bands = np.sqrt(sums / np.maximum(sums.sum(axis=1, keepdims=True), 1e-15))
    half = size // 2
    early = np.sqrt(np.mean(grains[:, :max(1, half)]**2, axis=1))
    late = np.sqrt(np.mean(grains[:, half:]**2, axis=1))
    slope = .32 * (late - early) / np.maximum(early + late, 1e-8)
    level = .65 * np.maximum(-72, 20*np.log10(np.maximum(rms, 1e-8))) / 36
    return np.column_stack([bands, level, slope]), rms


def analyse(x, starts, size, rate):
    parts = [describe(frames(x, starts[i:i+128], size), rate)
             for i in range(0, len(starts), 128)]
    features, levels = zip(*parts)
    return np.concatenate(features), np.concatenate(levels)


def sequence(emissions, candidates, tracks, starts, hop, jump, repeat):
    """Viterbi on the retained candidates. Same-address repeats are charged separately."""
    accumulated = emissions[0].copy()
    predecessors = []
    for i in range(1, len(candidates)):
        old, new = candidates[i-1][:, None], candidates[i][None, :]
        deviation = abs(starts[new] - starts[old] - hop)
        transition = jump * np.where(tracks[old] == tracks[new], np.minimum(1, deviation/(4*hop)), 1)
        transition = np.where(old == new, repeat, transition)
        all_costs = accumulated[:, None] + transition
        parent = all_costs.argmin(axis=0)
        predecessors.append(parent)
        accumulated = emissions[i] + all_costs[parent, np.arange(len(parent))]
    idx = int(accumulated.argmin())
    path = [candidates[-1, idx]]
    for i in range(len(predecessors)-1, -1, -1):
        idx = predecessors[i][idx]
        path.append(candidates[i, idx])
    return np.array(path[::-1])


def choose(target_features, levels, corpus, tracks, starts, hop, mode, jump, repeat, seed):
    chosen = np.full(len(levels), -1, dtype=int)
    active = levels > 1e-4
    rng = np.random.default_rng(seed)
    if mode == "shuffle":
        chosen[active] = rng.integers(0, len(corpus), np.count_nonzero(active))
        return chosen
    # Each audible phrase has its own traceback. Rests break continuity.
    boundaries = np.where(np.diff(np.r_[False, active, False]))[0]
    for left, right in boundaries.reshape(-1, 2):
        ids, values = [], []
        for feature in target_features[left:right]:
            distance = ((corpus - feature)**2).sum(axis=1)
            k = min(40, len(distance))
            subset = np.argsort(distance, kind="stable")[:k]
            ids.append(subset)
            values.append(distance[subset])
        ids = np.array(ids)
        if mode == "nearest":
            chosen[left:right] = ids[:, 0]
        else:
            chosen[left:right] = sequence(np.array(values), ids, tracks, starts, hop, jump, repeat)
    return chosen


def make_score_svg(score):
    width, left, right = 960, 190, 30
    tracks = score['sources']
    height = 158 + 61 * len(tracks)
    duration = score['samples'] / score['sample_rate']
    scale = (width-left-right)/score['samples']
    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
                '<title>Grain provenance. Time runs left to right. Height within each row is source position.</title>',
                f'<rect width="{width}" height="{height}" fill="#15201f"/>',
                '<g font-family="sans-serif" fill="#eee7d3">',
                '<text x="24" y="36" font-size="24">Grain Museum</text>',
                '<text x="24" y="60" font-size="14">Source score   /   Time →     •     Higher marks draw from later in a recording.</text>']
    for j, spec in enumerate(tracks):
        y = 92+j*61
        label = escape(spec['name'])
        if len(spec['name']) > 21:
            label = escape(spec['name'][:18] + '…')
        elements += [f'<text x="24" y="{y+23}" font-size="14">{j+1:02d}   {label}</text>',
                     f'<rect x="{left}" y="{y}" width="{width-left-right}" height="41" fill="#24312f"/>']
    for event in score['events']:
        j = event['source']
        if j is None:
            continue
        x = left + event['at']*scale
        y = 126 + j*61 - 30*event['from']/max(1, tracks[j]['render_samples']-score['grain'])
        w = max(.9, min(score['hop'],score['samples']-event['at'])*scale)
        elements.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="4" fill="{COLORS[j%len(COLORS)]}"/>')
    for t in np.linspace(0,duration,7):
        x = left + t*score['sample_rate']*scale
        elements.append(f'<text x="{x:.1f}" y="{height-21}" font-size="12" text-anchor="middle">{t:.1f}s</text>')
    return '\n'.join(elements+['</g></svg>'])


def follow_envelope(mix, target, rate):
    """Use 8 ms moving RMS to control the gain of the source-only mosaic."""
    window = max(3, round(.008 * rate))
    target_power = uniform_filter1d(target**2, window, mode='constant')
    mix_power = uniform_filter1d(mix**2, window, mode='constant')
    ratio = np.sqrt(np.maximum(0, target_power) / np.maximum(1e-12, mix_power))
    # A local hole caused by destructive overlap must not create a gain spike.
    return mix * np.minimum(ratio, 2.4)


def build(target_path, source_paths, out, mode="path", grain_ms=96, jump=.22, repeat=.36, seed=37, contour="detail"):
    out = Path(out)
    if out.exists():
        raise ValueError(f"output already exists: {out}. Choose a new directory.")
    if contour not in {"grain", "detail"}:
        raise ValueError("expected grain or detail contour")
    if mode not in {"path","nearest","shuffle"} or not 20 <= grain_ms <= 350:
        raise ValueError("expected path/nearest/shuffle and 20–350 ms grains")
    if not all(np.isfinite(v) and v >= 0 for v in (jump,repeat)) or seed < 0:
        raise ValueError("penalties and seed must be finite, nonnegative")
    rate, target = read_sound(target_path)
    size = min(len(target), max(8, round(grain_ms*rate/1000)))
    hop = max(1, size//4)
    positions = np.arange(0, len(target), hop)
    target_features, levels = analyse(target, positions, size, rate)
    signals, specs, features, energies, tracks, starts = [], [], [], [], [], []
    for j, path in enumerate(source_paths):
        path = Path(path)
        original_rate, src = read_sound(path)
        original_count = len(src)
        if rate != original_rate:
            divisor = math.gcd(rate,original_rate)
            src = resample_poly(src, rate//divisor, original_rate//divisor)
        last = max(0,len(src)-size)
        offsets = np.unique(np.r_[np.arange(0,last+1,hop), last])
        feature, energy = analyse(src, offsets, size, rate)
        keep = energy > 1e-5
        features.append(feature[keep])
        energies.append(energy[keep])
        starts.append(offsets[keep])
        tracks.append(np.full(keep.sum(),j))
        signals.append(np.pad(src,(0,size)))
        specs.append(dict(name=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          sample_rate=original_rate, samples=original_count, render_samples=len(src)))
    if not features or not any(len(x) for x in features):
        raise ValueError("corpus must contain at least one audible grain")
    corpus, energy, track, start = map(np.concatenate,(features, energies, tracks, starts))
    selected = choose(target_features, levels, corpus, track, start, hop, mode, jump, repeat, seed)
    taper = np.hanning(size+2)[1:-1]
    mix = np.zeros(len(target)+size)
    weights = np.zeros_like(mix)
    events = []
    for i, (pos, idx) in enumerate(zip(positions,selected)):
        sl = slice(pos,pos+size)
        weights[sl] += taper
        event = dict(at=int(pos),source=None)
        if idx >= 0:
            j, offset = int(track[idx]), int(start[idx])
            gain = min(5., levels[i]/energy[idx])
            mix[sl] += signals[j][offset:offset+size]*taper*gain
            event.update(source=j, **{'from':offset}, gain=float(gain),
                         distance=float(((target_features[i]-corpus[idx])**2).sum()))
        events.append(event)
    mix = mix[:len(target)] / weights[:len(target)]
    if contour == "detail":
        mix = follow_envelope(mix, target, rate)
    peak_gain = min(1., .95/max(1e-8,np.max(np.abs(mix))))
    audio = np.rint(mix*peak_gain*32767).astype('<i2')
    score = dict(format="grain-museum/1",mode=mode,contour=contour,sample_rate=rate,samples=len(target),
                 target=Path(target_path).name, target_sha256=hashlib.sha256(Path(target_path).read_bytes()).hexdigest(),
                 grain=size,hop=hop,penalties=dict(jump=jump,repeat=repeat),seed=seed,
                 peak_gain=peak_gain,sources=specs,events=events)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".grain-") as tmp:
        stage = Path(tmp)/"render"
        stage.mkdir()
        wavfile.write(stage/'mosaic.wav',rate,audio)
        (stage/'score.json').write_text(json.dumps(score,ensure_ascii=False,indent=1)+'\n')
        (stage/'score.svg').write_text(make_score_svg(score))
        with (stage/'grains.csv').open('w',newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['target_seconds','source_index','name','source_seconds','gain','feature_cost'])
            for e in events:
                j = e['source']
                writer.writerow([f"{e['at']/rate:.6f}",j,specs[j]['name'] if j is not None else '',
                                 f"{e['from']/rate:.6f}" if j is not None else '',e.get('gain',0),e.get('distance','')])
        os.rename(stage,out)
    return score


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('sources',nargs='+',type=Path)
    parser.add_argument('-o','--out',required=True,type=Path,help="new output directory")
    parser.add_argument('--mode',choices=['path','nearest','shuffle'],default='path')
    parser.add_argument('--grain-ms',type=float,default=96)
    parser.add_argument('--jump',type=float,default=.22)
    parser.add_argument('--repeat',type=float,default=.36)
    parser.add_argument('--seed',type=int,default=37)
    parser.add_argument('--contour', choices=['detail','grain'], default='detail',
                        help='8 ms RMS detail or a single gain per grain')
    args=parser.parse_args()
    try:
        score=build(args.target,args.sources,args.out,args.mode,args.grain_ms,args.jump,args.repeat,args.seed,args.contour)
    except (ValueError,OSError,EOFError) as exc:
        parser.exit(2,f"grain-museum: {exc}\n")
    print(f"{len(score['events'])} grains • {score['samples']/score['sample_rate']:.3f} s • {args.out}/mosaic.wav")

if __name__ == "__main__":
    main()
