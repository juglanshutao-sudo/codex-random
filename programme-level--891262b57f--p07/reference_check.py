"""Compare first-pass FFmpeg LUFS against libebur128 on an independent sine wave."""
import argparse
import array
import ctypes as c
import ctypes.util
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave


def reference(pcm, rate):
    lib = c.CDLL(ctypes.util.find_library("ebur128") or "libebur128.so.1")
    lib.ebur128_init.argtypes = (c.c_uint, c.c_ulong, c.c_int)
    lib.ebur128_init.restype = c.c_void_p
    lib.ebur128_add_frames_short.argtypes = (c.c_void_p, c.POINTER(c.c_short), c.c_size_t)
    lib.ebur128_loudness_global.argtypes = (c.c_void_p, c.POINTER(c.c_double))
    lib.ebur128_destroy.argtypes = (c.POINTER(c.c_void_p),)
    handle = c.c_void_p(lib.ebur128_init(1, rate, 5))  # EBUR128_MODE_I = (1 << 2) | MODE_M
    if not handle:
        raise RuntimeError("libebur128_init failed")
    try:
        buffer = (c.c_short * len(pcm))(*pcm)
        result = c.c_double()
        if lib.ebur128_add_frames_short(handle, buffer, len(pcm)):
            raise RuntimeError("libebur128_add_frames_short failed")
        if lib.ebur128_loudness_global(handle, c.byref(result)):
            raise RuntimeError("libebur128_loudness_global failed")
        return result.value
    finally:
        lib.ebur128_destroy(c.byref(handle))


def check():
    rate = 48000
    cases = []
    with tempfile.TemporaryDirectory() as temp:
        for label, amplitude in (("tone", 0.10), ("quiet", 0.01), ("silence", 0)):
            pcm = array.array("h", (round(32767 * amplitude * math.sin(2 * math.pi * 997 * t / rate))
                                    for t in range(4 * rate)))
            truth = reference(pcm, rate)
            path = Path(temp) / (label + ".wav")
            if sys.byteorder == "big":
                pcm.byteswap()
            with wave.open(str(path), "wb") as out:
                out.setparams((1, 2, rate, 0, "NONE", ""))
                out.writeframes(pcm.tobytes())
            run = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                                  "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                                 capture_output=True, text=True, check=True)
            raw = json.loads(re.search(r'\{\s*"input_i".*?\}', run.stderr, re.S).group())
            measured = float(raw["input_i"])
            valid = abs(measured - truth) <= 0.15 if amplitude else truth == measured == -math.inf
            cases.append({"case": label, "amplitude": amplitude, "libebur128_lufs": truth if amplitude else None,
                          "raw_loudnorm": raw, "agreement_within_0.15_LU": valid})
    return cases


if __name__ == "__main__":
    cases = check()
    print(json.dumps(cases, indent=2, allow_nan=False))
    raise SystemExit(0 if all(row["agreement_within_0.15_LU"] for row in cases) else 1)
