"""Integer-angle score geometry and a rotating, band-limited PCM renderer."""
import math
import re

import numpy as np
from scipy import signal

TICKS = 720
RATE = 48000
OVERSAMPLE = 4
SHAPES = {
    "tongue": (0.045, 0.18, 0.28),
    "pluck": (0.018, 0.36, 1.7),
    "hold": (0.12, 0.20, 0.12),
    "swell": (0.43, 0.34, -0.28),
}


def insist(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, low, high, label):
    insist(type(value) in (int, float) and low <= value <= high, f"{label} 应在 {low} 至 {high} 之间")
    return value


def text_field(obj, key):
    value = obj[key]
    insist(isinstance(value, str) and 0 < len(value.strip()) <= 160 and
           all(ord(c) >= 32 for c in value), f"无效文字字段 {key}")
    return value


def integer(value, low, high, label):
    insist(type(value) is int, f"{label} 需要整数")
    return number(value, low, high, label)


def centres(ring):
    groups = integer(ring['groups'], 1, TICKS, 'groups')
    insist(TICKS % groups == 0, "groups 必须整除 720")
    step = TICKS // groups
    offsets = ring['offsets']
    insist(isinstance(offsets, list) and 1 <= len(offsets) <= step, '组内需要孔位')
    for x in offsets:
        integer(x, 0, step - 1, 'offset')
    points = [[g * step + x for x in offsets] for g in range(groups)]
    edited = set()
    for group, index, delta in ring.get('move', []):
        integer(group, 0, groups - 1, 'move group')
        integer(index, 0, len(offsets) - 1, 'move index')
        integer(delta, -TICKS, TICKS, 'move delta')
        insist((group, index) not in edited, "一孔只能挪一次")
        points[group][index] = (points[group][index] + delta) % TICKS
        edited.add((group, index))
    result = np.sort(np.asarray(points, dtype=int).ravel())
    width = number(ring['width'], 1, 180, 'width')
    gaps = np.diff(np.r_[result, result[0] + TICKS])
    insist(min(gaps) >= width, f"{ring['id']} 出现重合孔或交叠孔")
    return result


def period_ticks(ring):
    holes = set(centres(ring).tolist())
    anchor = min(holes)
    shifts = sorted((p - anchor) % TICKS or TICKS for p in holes)
    return next(s for s in shifts if {(p + s) % TICKS for p in holes} == holes)


def validate(score):
    insist(score['format'] == 1, '仅支持谱面格式 1')
    text_field(score, 'title')
    rings = score['rings']
    insist(isinstance(rings, list) and 2 <= len(rings) <= 8, '需要 2–8 个孔轨')
    ids = []
    for ring in rings:
        rid = text_field(ring, 'id')
        insist(re.fullmatch(r'[a-z][a-z0-9_-]{0,14}', rid), '轨号须为简短小写标识')
        insist(rid not in ids, '轨号重复')
        ids.append(rid)
        text_field(ring, 'name')
        centres(ring)
        number(ring['pan'], -1, 1, 'pan')
        number(ring['cutoff'], 200, 14000, 'cutoff')
    listening = score['listening']
    insist(isinstance(listening, list) and 2 <= len(listening) <= len(ids) and
           all(x in ids for x in listening) and len(set(listening)) == len(listening), '无效的盲听轨号')
    movements = score['movements']
    insist(isinstance(movements, list) and 1 <= len(movements) <= 8, '需要 1–8 个乐段')
    previous_speed = None
    seconds = 0
    for m in movements:
        text_field(m, 'title')
        text_field(m, 'instruction')
        bpm = number(m['bpm'], 30, 300, 'bpm')
        beats = number(m['beats'], 1, 1000, 'beats')
        seconds += beats * 60 / bpm
        insist(seconds <= 180, '总谱最长 180 秒')
        speeds = m['motor']
        insist(2 <= len(speeds) <= 256 and speeds[0][0] == 0 and speeds[-1][0] == beats,
               'motor 必须覆盖全段')
        last = -1
        for beat, speed in speeds:
            number(beat, 0, beats, 'motor beat')
            number(speed, 1, 24, 'motor rps')
            insist(beat > last, 'motor 拍点须递增')
            last = beat
        insist(previous_speed is None or previous_speed == speeds[0][1], '乐段间转速必须连续')
        previous_speed = speeds[-1][1]
        gates = m['gates']
        insist(0 < len(gates) <= 512, '每段需要 1–512 条气门')
        end = dict.fromkeys(ids, 0)
        for start, duration, rid, pressure, shape in sorted(gates, key=lambda x: x[0]):
            insist(rid in ids and shape in SHAPES, '无效轨号或奏法')
            number(start, 0, beats, 'gate beat')
            number(duration, 0.02, beats, 'gate length')
            number(pressure, 0.01, 1, 'gate pressure')
            insist(start + 1e-9 >= end[rid] and start + duration <= beats + 1e-9,
                   f'{rid} 同轨气门重叠或超出乐段')
            end[rid] = start + duration


def phase_at(t, knots, initial=0.0):
    """Integrate a piecewise-linear speed curve, including the knot endpoints."""
    k, speed = np.asarray(knots, dtype=float).T
    lengths = np.diff(k)
    prefixes = np.r_[0, np.cumsum(lengths * (speed[:-1] + speed[1:]) / 2)]
    part = np.clip(np.searchsorted(k, t, side='right') - 1, 0, len(k) - 2)
    dt = t - k[part]
    slopes = np.diff(speed) / lengths
    return initial + prefixes[part] + speed[part] * dt + 0.5 * slopes[part] * dt**2


def mask_table(ring):
    """A rounded opening spans width ticks from edge to edge. Wrap at tick 720."""
    resolution = 64
    size = TICKS * resolution
    table = np.zeros(size)
    width = ring['width']
    offsets = np.arange(-math.floor(width * resolution / 2), math.floor(width * resolution / 2) + 1)
    profile = (1 + np.cos(2 * np.pi * offsets / (width * resolution))) / 2
    for p in centres(ring):
        table[(p * resolution + offsets) % size] += profile
    return table - table.mean()


def pressure_at(phase, table):
    index = (np.remainder(phase, 1) * len(table)) % len(table)
    left = index.astype(np.int64)
    frac = index - left
    return table[left] * (1 - frac) + table[(left + 1) % len(table)] * frac


def envelope(u, style):
    attack, release, decay = SHAPES[style]
    attack_gain = np.sin(np.pi / 2 * np.clip(u / attack, 0, 1))**2
    release_gain = np.sin(np.pi / 2 * np.clip((1 - u) / release, 0, 1))**2
    return attack_gain * release_gain * np.exp(-decay * u)


def decimate(wave, factor):
    return signal.resample_poly(wave, 1, factor, window=('kaiser', 9)) if factor > 1 else wave


def timeline(score):
    """Use one sample clock; round absolute frame boundaries only once."""
    start = 0.0
    spans = []
    knots = []
    for movement in score['movements']:
        spb = 60 / movement['bpm']
        stop = start + movement['beats'] * spb
        spans.append((start, round(start * RATE), round(stop * RATE)))
        points = [(start + beat * spb, speed) for beat, speed in movement['motor']]
        knots.extend(points[1:] if knots else points)
        start = stop
    return spans, knots


def render(score):
    """Gate continuously shared motor phase. Allocate scratch buffers for active notes only."""
    rings = {r['id']: r for r in score['rings']}
    tables = {key: mask_table(r) for key, r in rings.items()}
    spans, knots = timeline(score)
    stereo = np.zeros((spans[-1][2], 2))
    for movement, (origin, _, end) in zip(score['movements'], spans):
        spb = 60 / movement['bpm']
        for start, length, key, gain, style in movement['gates']:
            first = round((origin + start * spb) * RATE)
            last = min(end, round((origin + (start + length) * spb) * RATE))
            # Filter half-width is 10 output samples. Include 16 beyond each
            # internal block to make its retained output equal a single long FIR.
            raw = np.empty(last - first)
            for block in range(first, last, RATE):
                stop = min(block + RATE, last)
                lo, hi = max(first, block - 16), min(last, stop + 16)
                frame = np.arange(lo * OVERSAMPLE, hi * OVERSAMPLE) / OVERSAMPLE
                phase = phase_at(frame / RATE, knots)
                u = (frame - first) / (last - first)
                wave = pressure_at(phase, tables[key]) * gain * envelope(u, style)
                raw[block-first:stop-first] = decimate(wave, OVERSAMPLE)[block-lo:stop-lo]
            # Small voicing filter tails have room to settle after the closing valve.
            ring = rings[key]
            padded = np.pad(raw, (0, min(len(stereo) - last, round(0.03 * RATE))))
            sos = signal.butter(2, ring['cutoff'], fs=RATE, output='sos')
            note = signal.sosfilt(sos, padded)
            angle = (ring['pan'] + 1) * np.pi / 4
            stereo[first:first + len(note)] += note[:, None] * [np.cos(angle), np.sin(angle)]
    peak = np.max(np.abs(stereo))
    insist(peak > 0, '谱面无声')
    return stereo * (10**(-1.5 / 20) / peak)


def comparison_tone(ring, seconds=1.5):
    t = np.arange(round(RATE * OVERSAMPLE * seconds)) / (RATE * OVERSAMPLE)
    raw = pressure_at(10 * t, mask_table(ring))
    fade = np.minimum(np.clip(t / 0.05, 0, 1), np.clip((seconds - t) / 0.05, 0, 1))
    return decimate(raw * np.sin(np.pi / 2 * fade)**2, OVERSAMPLE)
