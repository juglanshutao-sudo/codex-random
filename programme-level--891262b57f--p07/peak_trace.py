"""Localize a globally rejected peak with per-channel 192 kHz reconstruction."""
import math
import re
import subprocess
import tempfile

RATE = 192000
WINDOW = 19200
METHOD = "192 kHz resampling; 100 ms channel peak windows; decoded stream time"
CHANNEL = re.compile(r"lavfi\.astats\.(\d+)\.Peak_level=(\S+)")


def read_windows(lines, channels):
    start = None
    values = {}
    position = 0
    for line in lines:
        if line.startswith("frame:"):
            match = re.search(r"\bpts:(\d+)", line)
            if start is not None or not match or int(match[1]) != position:
                raise ValueError("Discontinuous localization frame metadata.")
            start = position
            values = {}
        elif match := CHANNEL.fullmatch(line.rstrip()):
            values[int(match[1])] = float(match[2])
        elif line.startswith("lavfi.astats.Overall.Number_of_samples="):
            size = int(float(line.split("=", 1)[1]))
            if (start is None or not 0 < size <= WINDOW or len(values) != channels or
                    any(math.isnan(v) or v == math.inf for v in values.values())):
                raise ValueError("Incomplete localization channels or window.")
            position = start + size
            yield start, position, values
            start = None
    if start is not None or position == 0:
        raise ValueError("Incomplete localization scan.")


def summarize(windows, limit):
    events = []
    count = 0
    highest = -math.inf
    for start, end, levels in windows:
        count += 1
        peak = max(levels.values())
        highest = max(peak, highest)
        hot = sorted(k for k, v in levels.items() if v > limit)
        if not hot:
            continue
        start_s, end_s = start / RATE, end / RATE
        if events and events[-1]["end_s"] == start_s:
            current = events[-1]
            current["end_s"] = end_s
            current["channels"] = sorted(set(current["channels"]) | set(hot))
            if peak > current["local_peak_dbtp"]:
                current.update(local_peak_dbtp=peak, worst_window_start_s=start_s)
        else:
            events.append({"start_s": start_s, "end_s": end_s, "channels": hot,
                           "local_peak_dbtp": peak, "worst_window_start_s": start_s})
    return {"state": "located" if events else "no_local_crossing", "method": METHOD,
            "windows_scanned": count, "local_max_dbtp": highest if math.isfinite(highest) else None,
            "events": events}


def scan(path, index, channels, limit, global_peak):
    filters = (f"aresample={RATE}:osf=dbl,asetpts=N/SR/TB,asetnsamples=n={WINDOW}:p=0,"
               "astats=metadata=1:reset=1:measure_perchannel=Peak_level:measure_overall=Number_of_samples,"
               "ametadata=print:file=-")
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-i", str(path), "-map",
           f"0:{index}", "-af", filters, "-f", "null", "-"]
    try:
        with tempfile.TemporaryFile(mode="w+t") as errors, subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=errors, text=True, errors="replace") as proc:
            try:
                result = summarize(read_windows(proc.stdout, channels), limit)
            finally:
                proc.stdout.close()
            if proc.wait():
                errors.seek(0)
                raise ValueError(errors.read(2048).strip() or "FFmpeg localization failed.")
        local_max = result["local_max_dbtp"]
        result["local_minus_global_db"] = None if local_max is None else round(local_max - global_peak, 6)
        return result
    except (OSError, ValueError) as error:
        return {"state": "scan_error", "method": METHOD, "events": [], "detail": str(error)}
