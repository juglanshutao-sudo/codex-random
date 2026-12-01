"""Inspect broadband Schroeder decay windows in an integer PCM impulse-response WAV."""
import argparse
from array import array
import bisect
import csv
import json
import math
from pathlib import Path
import sys
import wave

WINDOWS = {'EDT': (0, 10), 'T20': (5, 25), 'T30': (5, 35)}


def read_channel(path, channel, start):
    with wave.open(str(path), 'rb') as source:
        width, channels, rate, frames = (source.getsampwidth(), source.getnchannels(),
                                         source.getframerate(), source.getnframes())
        if not (1 <= channel <= channels):
            raise ValueError(f'channel must be between 1 and {channels}')
        if width not in (1, 2, 3, 4) or frames == 0 or rate < 1:
            raise ValueError('expected nonempty 8/16/24/32-bit integer PCM WAV')
        if not math.isfinite(start) or not 0 <= start < frames / rate:
            raise ValueError('start must be within the recording')
        offset = round(start * rate)
        if offset >= frames:
            raise ValueError('start rounds past the last sample')
        source.setpos(offset)
        samples = array('d')
        frame_width = width * channels
        scale = 1 << (width * 8 - 1)
        remaining = frames - offset
        while remaining:
            count = min(remaining, 8192)
            chunk = source.readframes(count)
            if len(chunk) != count * frame_width:
                raise ValueError('truncated PCM data')
            for pos in range((channel - 1)*width, len(chunk), frame_width):
                value = (chunk[pos] - 128 if width == 1 else
                         int.from_bytes(chunk[pos:pos+width], 'little', signed=True))
                samples.append(value/scale)
            remaining -= count
    info = dict(sample_rate_hz=rate, bits=8*width, channels=channels,
                channel=channel, start_frame=offset, source_frames=frames)
    return samples, info


def fit_window(atten, energy, rate, high, low, noise, active_end):
    size = len(atten)
    a = bisect.bisect_left(atten, high)
    b = bisect.bisect_right(atten, low) - 1
    rejected = []
    fit = dict(range_db=[-high, -low], status='rejected', seconds=None,
               reasons=rejected, points=max(0, b-a+1))
    if a > b or b >= size or atten[-1] < low or atten[a] > high + 1 or atten[b] < low - 1:
        rejected.append('incomplete_window')
        return fit
    n = b - a + 1
    fit.update(start_s=a/rate, end_s=b/rate)
    if n < 8 or (n-1)/rate < .005:
        rejected.append('window_too_short')
        return fit
    mean_x = (a+b) / 2
    mean_y = -math.fsum(atten[a:b+1]) / n
    xx = n * (n*n-1) / 12
    xy = math.fsum((i-mean_x)*(-atten[i]-mean_y) for i in range(a, b+1))
    yy = math.fsum((atten[i]+mean_y)**2 for i in range(a, b+1))
    slope = xy/xx * rate
    if slope >= 0 or yy == 0:
        rejected.append('flat_window')
        return fit
    rss = max(0, yy - xy*xy/xx)
    r2 = 1 - rss/yy
    fit.update(slope_db_s=slope, intercept_db=mean_y - slope*mean_x/rate,
               r_squared=r2, rms_residual_db=math.sqrt(rss/n))
    residual_noise = noise * (active_end + 1 - b)
    margin = 10*math.log10(energy[b]/residual_noise) if residual_noise else None
    fit.update(endpoint_background_margin_db=margin,
               post_window_active_s=max(0, active_end-b)/rate)
    if margin is not None and margin < 10:
        rejected.append('noise_margin_below_10_db')
    if (active_end-b)/rate < 10/-slope:
        rejected.append('insufficient_observed_tail')
    if r2 < .98:
        rejected.append('poor_linearity')
    if not rejected:
        fit.update(status='accepted', seconds=-60/slope)
    return fit


def analyze(samples, rate, tail_fraction=.1):
    if not .01 <= tail_fraction <= .5:
        raise ValueError('tail fraction must be 0.01 through 0.5')
    size = len(samples)
    if size == 0:
        raise ValueError('empty signal')
    energy = array('d', [0]) * size
    total = 0.
    active_end = -1
    for i in range(size - 1, -1, -1):
        value = samples[i]
        if active_end < 0 and value != 0:
            active_end = i
        total += value*value
        energy[i] = total
    atten = array('d', (-10*math.log10(e/total) if e else math.inf for e in energy))
    observed = active_end + 1
    tail_size = math.ceil(observed * tail_fraction)
    tail_start = observed - tail_size
    noise = (math.fsum(x*x for x in samples[tail_start:observed]) / tail_size
             if tail_size else 0.)
    prior_start = max(0, tail_start - tail_size)
    prior_size = tail_start - prior_start
    prior_power = (math.fsum(x*x for x in samples[prior_start:tail_start]) / prior_size
                   if prior_size else None)
    guard_power = max(noise, prior_power or 0.)
    fits = {name: fit_window(atten, energy, rate, high, low, guard_power, active_end)
            for name, (high, low) in WINDOWS.items()}
    if not total:
        for fit in fits.values():
            fit['reasons'] = ['silent_signal']
    report = dict(analysis='broadband raw Schroeder integral', duration_s=size/rate,
                  noise_tail_fraction=tail_fraction, noise_tail_samples=tail_size,
                  observed_frames=observed, excluded_trailing_zero_frames=size-observed,
                  noise_tail_start_relative_frame=tail_start,
                  tail_mean_square_fs=noise, preceding_mean_square_fs=prior_power,
                  preceding_window_start_relative_frame=prior_start,
                  guard_mean_square_fs=guard_power, fits=fits)
    return report, atten


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav', type=Path)
    p.add_argument('--channel', type=int, default=1, help='1-based channel (default 1)')
    p.add_argument('--start', type=float, default=0, metavar='SECONDS',
                   help='time origin, measured from file start (default 0)')
    p.add_argument('--tail-fraction', type=float, default=.1,
                   help='trailing proportion used to estimate mean square background (default 0.1)')
    p.add_argument('--curve', type=Path, help='write per-sample EDC as CSV')
    args = p.parse_args()
    try:
        samples, info = read_channel(args.wav, args.channel, args.start)
        report, atten = analyze(samples, info['sample_rate_hz'], args.tail_fraction)
        report.update(info)
        if args.curve:
            if args.wav.resolve() == args.curve.resolve() or (args.curve.exists() and args.wav.samefile(args.curve)):
                raise ValueError('curve output must have a different path from the input')
            with args.curve.open('w', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(['source_frame', 'elapsed_s', 'edc_db'])
                for i, value in enumerate(atten):
                    writer.writerow([info['start_frame']+i, i/info['sample_rate_hz'],
                                     -value if math.isfinite(value) else ''])
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, EOFError, wave.Error, ValueError) as exc:
        p.exit(2, f'decay: {exc}\n')


if __name__ == '__main__':
    main()
