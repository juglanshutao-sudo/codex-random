"""Optional external verification using FFmpeg's installed public libavutil ABI."""
import ctypes
import ctypes.util
import json
from timecode import CLOCKS


def main():
    path = ctypes.util.find_library("avutil")
    if not path:
        raise SystemExit("libavutil unavailable")
    lib = ctypes.CDLL(path)
    adjust = lib.av_timecode_adjust_ntsc_framenum2
    adjust.argtypes = [ctypes.c_int, ctypes.c_int]
    adjust.restype = ctypes.c_int
    counts = {}
    for name in ("29.97df", "59.94df"):
        clock = CLOCKS[name]
        # Every minute transition, a short stride through the entire day,
        # and both extreme frame values; FFmpeg returns nominal label indices.
        frames = {0, clock.day - 1, *range(0, clock.day, 103)}
        for minute in range(1, 1440):
            start = minute * 60 * clock.nominal - clock.drop * (minute - minute // 10)
            frames.update(range(start - 2, start + clock.drop + 3))
        for frame in frames:
            nominal = adjust(frame, clock.nominal)
            s, f = divmod(nominal, clock.nominal)
            m, s = divmod(s, 60)
            h, m = divmod(m, 60)
            label = f"{h:02}:{m:02}:{s:02};{f:02}"
            assert clock.format(frame) == label and clock.parse(label) == frame, (name, frame, label)
        counts[name] = len(frames)
    print(json.dumps({"library": path, "matching_labels": counts}, sort_keys=True))


if __name__ == "__main__":
    main()
