"""Broadband energy-decay estimators. Time in seconds, power levels in dB."""
import argparse
import io
import json
import math
import statistics
import wave


def reject(reason, **diagnostics):
    return {"status": "unavailable", "reason": reason, "t20_s": None, **diagnostics}


def regression(times, levels):
    xmean, ymean = statistics.fmean(times), statistics.fmean(levels)
    xx = sum((x - xmean) ** 2 for x in times)
    yy = sum((y - ymean) ** 2 for y in levels)
    xy = sum((x - xmean) * (y - ymean) for x, y in zip(times, levels))
    slope = xy / xx
    return slope, ymean - slope * xmean, min(1.0, xy * xy / (xx * yy)) if yy else 0.0


def reverse_integral(power, stop, floor=0.0, residual=0.0):
    energy = [0.0] * stop
    total = residual
    for i in range(stop - 1, -1, -1):
        total += power[i] - floor
        energy[i] = total
    return energy


def fit_window(energy, rate, upper=-5.0, lower=-25.0):
    if not energy or energy[0] <= 0:
        return reject("zero_energy")
    levels = []
    first = None
    for i, value in enumerate(energy):
        if value <= 0:
            break
        relative = value / energy[0]
        # An abrupt finite tail can have a positive subnormal energy ratio rounded to zero.
        log_ratio = math.log10(relative) if relative else math.log10(value) - math.log10(energy[0])
        db = 10 * log_ratio
        if first is None and db <= upper:
            first = i
        if first is not None:
            levels.append(db)
            if db <= lower:
                if len(levels) < 4:
                    return reject("too_few_fit_samples")
                times = [j / rate for j in range(first, i + 1)]
                slope, _, r2 = regression(times, levels)
                if slope >= 0:
                    return reject("nondecaying_fit")
                return {"status": "ok", "t20_s": -60 / slope, "slope_db_s": slope,
                        "r2": r2, "fit_start_s": first / rate, "fit_end_s": i / rate}
    return reject("incomplete_fit_range")


def describe_shape(energy, rate):
    """Compare early and late local slopes on the same integrated energy curve."""
    early = fit_window(energy, rate, 0, -10)
    late = fit_window(energy, rate, -15, -25)
    if any(window["status"] != "ok" for window in (early, late)):
        return {"status": "unavailable", "reason": "missing_local_fit"}
    ratio = late["t20_s"] / early["t20_s"]
    flag = "similar"
    if ratio >= 1.5:
        flag = "slower_late_decay"
    elif ratio <= 1 / 1.5:
        flag = "faster_late_decay"
    return {"status": "ok", "flag": flag, "late_over_early": ratio,
            "early_extrapolated_s": early["t20_s"], "late_extrapolated_s": late["t20_s"],
            "early_window_s": [early["fit_start_s"], early["fit_end_s"]],
            "late_window_s": [late["fit_start_s"], late["fit_end_s"]]}


def compensated(power, rate, shape=False):
    block = max(8, round(0.010 * rate))
    n = len(power)
    counts = n // block
    if counts < 12:
        return reject("too_short_for_floor")
    # Estimate receiver noise in equal-duration frames, so one spike cannot set the floor.
    means = [statistics.fmean(power[j:j + block]) for j in range(0, n - block + 1, block)]
    tail = means[-max(4, len(means) // 8):]
    floor = statistics.median(tail)
    if floor <= 0:
        return reject("unobservable_floor")
    half = len(tail) // 2
    left, right = statistics.median(tail[:half]), statistics.median(tail[-half:])
    diagnostics = {"noise_db_re_peak_sample": 10 * math.log10(floor)}
    if min(left, right) <= 0 or max(left, right) / min(left, right) > 4:
        return reject("nonstationary_tail", **diagnostics)
    peak = means.index(max(means))
    times, levels = [], []
    for j in range(peak, len(means)):
        clean = means[j] - floor
        if clean <= floor * 10 ** 0.8:
            break
        times.append((j + 0.5) * block / rate)
        levels.append(10 * math.log10(clean))
    if len(times) < 4:
        return reject("insufficient_decay_above_floor", **diagnostics)
    slope, intercept, _ = regression(times, levels)
    if slope >= 0:
        return reject("nondecaying_block_fit", **diagnostics)
    crossing = (10 * math.log10(floor) - intercept) / slope
    if not 0 < crossing < n / rate:
        return reject("unobserved_noise_intersection", **diagnostics)
    cut = round(crossing * rate)
    # Model power at the first omitted sample, in the same units as summed power.
    tail_power = 10 ** ((intercept + slope * cut / rate) / 10)
    residual = tail_power / -math.expm1(slope * math.log(10) / (10 * rate))
    energy = reverse_integral(power, cut, floor, residual)
    fit = fit_window(energy, rate)
    diagnostics["intersection_s"] = crossing
    if fit["status"] == "ok":
        margin = -slope * (crossing - fit["fit_end_s"])
        diagnostics["endpoint_margin_db"] = margin
        if margin < 5:
            return reject("endpoint_near_noise_floor", **diagnostics)
        if shape:
            fit["shape"] = describe_shape(energy, rate)
    return {**fit, **diagnostics}


def estimate(samples, rate, *, shape=False):
    if not isinstance(rate, int) or rate <= 0:
        raise ValueError("sample rate must be a positive integer in Hz")
    if not samples or not all(math.isfinite(value) for value in samples):
        raise ValueError("a nonempty sequence of finite amplitudes is required")
    peak = max(abs(value) for value in samples)
    if peak == 0:
        return {"baseline": reject("zero_energy"), "compensated": reject("zero_energy")}
    power = [(value / peak) ** 2 for value in samples]
    energy = reverse_integral(power, len(power))
    baseline = fit_window(energy, rate)
    if shape and baseline["status"] == "ok":
        baseline["shape"] = describe_shape(energy, rate)
    return {"baseline": baseline, "compensated": compensated(power, rate, shape)}


def riff_data_length(stream):
    """Validate the full RIFF form and return the first data chunk's declared bytes."""
    physical_end = stream.seek(0, 2)
    stream.seek(0)
    header = stream.read(12)
    if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WAVE":
        raise ValueError("expected a RIFF/WAVE header")
    riff_end = 8 + int.from_bytes(header[4:8], "little")
    if not 12 <= riff_end <= physical_end:
        raise ValueError("invalid or truncated RIFF form length")
    offset = 12
    first_data = None
    while offset < riff_end:
        if riff_end - offset < 8:
            raise ValueError("incomplete RIFF chunk header")
        stream.seek(offset)
        chunk = stream.read(8)
        if len(chunk) != 8:
            raise ValueError("truncated RIFF chunk header")
        size = int.from_bytes(chunk[4:], "little")
        if chunk[:4] == b"data" and first_data is None:
            first_data = size
        offset += 8 + size + size % 2
        if offset > riff_end:
            raise ValueError("RIFF chunk or its padding exceeds the declared form length")
    if first_data is None:
        raise ValueError("WAV data chunk missing")
    stream.seek(0)
    return first_data


def read_wav(path, channel=1):
    with open(path, "rb") as source:
        # The CLI also accepts paths to a FIFO. Buffer only nonseekable input for validation.
        stream = source if source.seekable() else io.BytesIO(source.read())
        declared = riff_data_length(stream)
        with wave.open(stream, "rb") as wav:
            channels = wav.getnchannels()
            rate, width, count = wav.getframerate(), wav.getsampwidth(), wav.getnframes()
            if not 1 <= channel <= channels:
                raise ValueError(f"channel must be between 1 and {channels}")
            if wav.getcomptype() != "NONE" or width not in (1, 2, 3, 4):
                raise ValueError("expected uncompressed integer PCM WAV, 8/16/24/32 bit")
            frame_bytes = channels * width
            if declared != frame_bytes * count:
                raise ValueError("incomplete WAV frame data")
            data = wav.readframes(count)
            if len(data) != declared:
                raise ValueError("truncated WAV frame data")
    samples = []
    for p in range((channel - 1) * width, len(data), frame_bytes):
        integer = int.from_bytes(data[p:p + width], "little", signed=width > 1)
        if width == 1:
            integer -= 128
        samples.append(integer / (2 ** (8 * width - 1)))
    return samples, rate

def main():
    parser = argparse.ArgumentParser(description="Estimate broadband T20 from an impulse-response PCM WAV")
    parser.add_argument("wav")
    parser.add_argument("--channel", type=int, default=1, help="1-based channel (default 1)")
    parser.add_argument("--shape", action="store_true", help="compare early and late local decay slopes")
    parser.add_argument("--start", type=float, help="first included time in the WAV (seconds)")
    parser.add_argument("--end", type=float, help="exclusive end time in the WAV (seconds)")
    args = parser.parse_args()
    try:
        samples, rate = read_wav(args.wav, args.channel)
        location = {}
        if args.start is not None or args.end is not None:
            start = 0.0 if args.start is None else args.start
            end = len(samples) / rate if args.end is None else args.end
            if not 0 <= start < end <= len(samples) / rate:
                raise ValueError("expected 0 <= start < end <= recording duration in seconds")
            first, last = round(start * rate), round(end * rate)
            if first == last:
                raise ValueError("selected time window contains no samples")
            samples = samples[first:last]
            location = {"source_start_s": first / rate, "source_end_s": last / rate}
        result = estimate(samples, rate, shape=args.shape)
    except (ValueError, OSError, EOFError, wave.Error) as exc:
        parser.exit(2, f"input error: {exc}\n")
    print(json.dumps({"sample_rate_hz": rate, "channel": args.channel,
                      "duration_s": len(samples) / rate, **location, **result}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
