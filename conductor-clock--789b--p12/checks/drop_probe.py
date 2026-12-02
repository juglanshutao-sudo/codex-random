"""Cross-check minute transitions against installed FFmpeg, plus known exact labels."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timebase import RATES

known = {0:"00:00:00;00", 1799:"00:00:59;29", 1800:"00:01:00;02",
         17981:"00:09:59;29", 17982:"00:10:00;00", 107891:"00:59:59;29",
         107892:"01:00:00;00", 2589407:"23:59:59;29"}
for n, address in known.items():
    assert RATES["29.97df"].address(n) == address
    print(n, address)
lib = find_library("avutil")
if lib:
    adjust = c.CDLL(lib).av_timecode_adjust_ntsc_framenum2
    adjust.argtypes = (c.c_int, c.c_int)
    adjust.restype = c.c_int
for key in ["29.97df", "59.94df"]:
    rate = RATES[key]
    frame = 0
    tested = 0
    for minute in range(1440):
        for n in range(max(0, frame-5), min(rate.day, frame+6)):
            address = rate.address(n)
            assert rate.frame(address) == n
            if lib:
                h, m, s, f = map(int, address.replace(";", ":").split(":"))
                assert ((h * 60 + m) * 60 + s) * rate.nominal + f == adjust(n, rate.nominal)
            tested += 1
        frame += 60 * rate.nominal - (rate.drop if minute % 10 else 0)
    assert frame == rate.day
    print(key, tested, "boundary frames checked", f"with {lib}" if lib else "(FFmpeg unavailable)")
