"""Sample-held, equal-phase radial envelope geometry. Lengths are micrometres."""
import math
import sys
from array import array
import wave
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Settings:
    rpm: Fraction = Fraction(45)
    sectors: int = 72
    half_width: float = 9
    scale: float = 58
    target: float = 12
    fixed: float = 74
    pmin: float = 38
    pmax: float = 154
    outer: float = 3000
    band: float = 1500

    def validate(self):
        if not 1 <= self.rpm <= 200 or not 4 <= self.sectors <= 720:
            raise ValueError("RPM must be 1–200 and sectors 4–720")
        lengths = (self.half_width, self.scale, self.target, self.fixed, self.pmin,
                   self.pmax, self.outer, self.band)
        if any(not math.isfinite(v) or not 0 <= v <= 1e8 for v in lengths):
            raise ValueError("lengths must be finite and between 0 and 100,000,000 µm")
        if not 0 < self.pmin <= self.pmax or self.fixed <= 0 or not 0 < self.band <= self.outer:
            raise ValueError("require 0 < min pitch ≤ max pitch, fixed pitch > 0, and 0 < band ≤ outer radius")


def load_pcm(path):
    with wave.open(str(path), "rb") as stream:
        channels, width, rate, nframes, codec, _ = stream.getparams()
        if channels != 1:
            raise ValueError("input must be mono PCM WAV (convert stereo explicitly)")
        if codec != "NONE" or width not in (1, 2, 3, 4):
            raise ValueError("input must be an 8-, 16-, 24- or 32-bit integer PCM WAV")
        if not 0 < nframes <= 8_000_000 or rate <= 0:
            raise ValueError("input must contain 1–8,000,000 mono frames at a positive rate")
        raw = stream.readframes(nframes)
    if len(raw) != nframes * width:
        raise ValueError("truncated WAV payload")
    if width == 1:
        vals = array('h', (v - 128 for v in raw))
    elif width == 3:
        vals = array('i', (int.from_bytes(raw[i:i+3], 'little', signed=True) for i in range(0, len(raw), 3)))
    else:
        vals = array('h' if width == 2 else 'i')
        vals.frombytes(raw)
        if sys.byteorder != 'little':
            vals.byteswap()
    return vals, rate, 2 ** (8*width-1)


def build(pcm, rate, full_scale, cfg):
    cfg.validate()
    frames_per_turn = Fraction(60*rate, 1) / cfg.rpm
    turns_exact = len(pcm) / frames_per_turn
    count = math.ceil(turns_exact)
    if count * cfg.sectors > 75000:
        raise ValueError("proof exceeds 75,000 angular cells; reduce duration, sectors or RPM")
    bins = []
    pairs = []
    def measure(turn, start, end):
        lo = (turn + start) * frames_per_turn
        hi = (turn + end) * frames_per_turn
        i, j = math.floor(lo), min(len(pcm), math.ceil(hi))
        peak = max(map(abs, pcm[i:j])) / full_scale
        return dict(start_s=float(lo/rate), end_s=float(hi/rate), frame_start=i,
                    frame_stop=j, peak=peak, half_um=cfg.half_width + cfg.scale*peak)

    for turn in range(count):
        coverage = min(Fraction(1), turns_exact-turn)
        for sector in range(math.ceil(coverage*cfg.sectors)):
            start = Fraction(sector, cfg.sectors)
            end = min(Fraction(sector+1, cfg.sectors), coverage)
            new = measure(turn, start, end)
            bins.append(dict(turn=turn, sector=sector, start=float(start), end=float(end), **new))
            if turn:
                old = measure(turn-1, start, end)
                pairs.append(dict(outer_turn=turn-1, inner_turn=turn, sector=sector,
                                  phase_start=float(start), phase_end=float(end),
                                  **{f"outer_{k}":v for k,v in old.items()},
                                  **{f"inner_{k}":v for k,v in new.items()}))
    demand = [cfg.pmin]*count
    for pair in pairs:
        wanted = cfg.target + pair['outer_half_um'] + pair['inner_half_um']
        for k in (pair['outer_turn'], pair['inner_turn']):
            demand[k] = min(cfg.pmax, max(demand[k], wanted))
    layouts = {}
    for name, pitches in [('fixed', [cfg.fixed]*count), ('adaptive', demand)]:
        radii = [cfg.outer]
        for p in pitches:
            radii.append(radii[-1]-p)
        used = (cfg.outer-radii[count-1]) + float(turns_exact-(count-1))*pitches[-1]
        if any(radii[b['turn']]-b['end']*pitches[b['turn']]-b['half_um'] <= 0 for b in bins):
            raise ValueError(f"{name} groove envelope reaches the origin; increase --outer or shorten the audio")
        layouts[name] = dict(pitches_um=pitches, start_radii_um=radii[:-1],
                             used_um=used, band_shortfall_um=max(0,used-cfg.band),
                             end_radius_um=cfg.outer-used, minimum_land_um=None,
                             deficit_cells=0, overlap_cells=0)
        for pair in pairs:
            a,b=pair['outer_turn'],pair['inner_turn']
            def sep(f):
                return (1-f)*pitches[a] + f*pitches[b]
            sep_min = min(sep(pair['phase_start']), sep(pair['phase_end']))
            land = sep_min-pair['outer_half_um']-pair['inner_half_um']
            pair[name+'_center_min_um'] = sep_min
            pair[name+'_land_um'] = land
        lands = [row[name+'_land_um'] for row in pairs]
        layouts[name].update(minimum_land_um=min(lands,default=None),
                             deficit_cells=sum(v < cfg.target-1e-8 for v in lands),
                             overlap_cells=sum(v < -1e-8 for v in lands))
    return dict(turns=float(turns_exact),frames=len(pcm),rate=rate,full_scale=full_scale,
                duration_s=len(pcm)/rate, paired_cells=len(pairs), layouts=layouts),bins,pairs
