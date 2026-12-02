"""Comparative shift evidence on the printed RGB values."""
from functools import lru_cache
from math import isqrt


def visible_plate(art):
    rgba = art.convert('RGBA')
    if rgba.getchannel('A').getextrema()[0] != 255:
        return None, 'nonopaque'
    rgb = rgba.convert('RGB')
    # Keep a tiny outlier from giving a nearly blank plate apparent contrast.
    spreads = []
    trim = (art.width * art.height) // 100
    for band in rgb.split():
        hist = band.histogram()
        def edge(indices):
            total = 0
            for i in indices:
                total += hist[i]
                if total > trim:
                    return i
        spreads.append(edge(range(255,-1,-1)) - edge(range(256)))
    if max(spreads) < 16:
        return None, 'low_contrast'
    return rgb, None


@lru_cache(maxsize=8192)
def alternatives(shift, near, far):
    candidates = {shift-3, shift-2, shift-1, shift+1, shift+2, shift+3,
                  near, far, (near+far)//2}
    # A texture with a proper subperiod p dividing s also matches at s/q
    # for at least one prime factor q of s/p. Probe these larger aliases.
    n = shift
    for q in range(2, isqrt(shift)+1):
        if n % q == 0:
            candidates.add(shift//q)
            while n % q == 0:
                n //= q
    if n > 1:
        candidates.add(shift//n)
    # Integer multiples of a genuine fundamental are naturally in phase.
    return sorted(t for t in candidates if t > 0 and t % shift != 0)


def add_controls(counts, row, pairs, y, stride, near, far):
    for a,b in pairs[y%stride::stride]:
        shift = b-a
        x = a + (shift + (y & 1))//2
        if shift not in counts:
            counts[shift] = {t:[0,0] for t in alternatives(shift,near,far)}
        for alt, tally in counts[shift].items():
            left = x - (alt+(y & 1))//2
            right = left + alt
            if left >= 0 and right < len(row):
                tally[0] += row[left] == row[right]
                tally[1] += 1


def compare_controls(counts):
    rivals = []
    for shift, controls in sorted(counts.items()):
        valid = [(m/n, n, t, m) for t,(m,n) in controls.items() if n >= 32]
        if valid:
            ratio, n, alt, m = max(valid)
            rivals.append(dict(shift_px=shift, alternative_px=alt, matches=m, samples=n,
                               agreement=round(ratio,6), tested_shifts_px=[item[2] for item in sorted(valid,key=lambda v:v[2])]))
    return rivals
