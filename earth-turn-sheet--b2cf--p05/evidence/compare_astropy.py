"""Independent optional reference: install astropy==8.0.3, then run this script."""
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
import astropy
from astropy.time import Time
from astropy.utils import iers

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sheet import epoch, parse_eop, parse_leaps

samples = ROOT / "samples"
daily = (samples / "finals2000A.daily").read_bytes()
historical = (samples / "finals2016.txt").read_bytes()
leaps = parse_leaps((samples / "leap-seconds.list").read_bytes())
iers.conf.auto_download = False
print(f"Astropy {astropy.__version__}   MJD UTC   |ΔUT1| s   |Δx| arcsec   |Δy| arcsec")
with tempfile.TemporaryDirectory() as tmp:
    # Version 8.0.3's reader indexes the first prediction row. Append a real
    # distant prediction to each excerpt lacking one, outside all queried intervals.
    for raw, epochs in [(historical, ["57753", "57753.25", "57753.5", "57753.99999", "57754", "57754.5"]),
                        (daily, ["61287", "61287.5", "61314.5", "61376.5", "61377", "61466.5"])]:
        file = Path(tmp) / "input.txt"
        file.write_bytes(raw if raw == daily else raw + daily.splitlines(keepends=True)[-1])
        oracle = iers.IERS_A.read(str(file))
        days = parse_eop(raw)
        for mjd in epochs:
            stamp = Time(float(mjd), format="mjd", scale="utc")
            reference = [oracle.ut1_utc(stamp), *oracle.pm_xy(stamp)]
            calculated = epoch(days, leaps, "all", Decimal(mjd))
            errors = [abs(float(calculated[key]) - qty.value)
                      for key, qty in zip(("ut1_utc_s", "pm_x_arcsec", "pm_y_arcsec"), reference)]
            print(mjd, *[f"{e:.4g}" for e in errors])
            assert max(errors) <= 1e-9

    lines = daily.splitlines(keepends=True)
    # Modify only two Bulletin B polar fields and the independent A flags on day 1.
    first = bytearray(lines[0])
    first[144:154] = b" " * 10
    first[16:17] = b"P"
    mixed = bytes(first) + b"".join(lines[1:])
    file.write_bytes(mixed)
    oracle = iers.IERS_A.read(str(file))
    t = Time(61287.5, format="mjd", scale="utc")
    bad_policy = epoch(parse_eop(mixed), leaps, "observed", Decimal("61287.5"))
    allowed = epoch(parse_eop(mixed), leaps, "all", Decimal("61287.5"))
    assert bad_policy["ut1_reason"] == "" and bad_policy["pm_reason"] == "grade_excluded"
    errors = [abs(float(allowed[k]) - qty.value) for k, qty in
              zip(("ut1_utc_s", "pm_x_arcsec", "pm_y_arcsec"), [oracle.ut1_utc(t), *oracle.pm_xy(t)])]
    assert max(errors) <= 1e-9
    print(f"mixed grade: observed {bad_policy['status']}, all max Δ={max(errors):.3g}")

    gap = lines[0] + b"".join(lines[2:])
    file.write_bytes(gap)
    oracle = iers.IERS_A.read(str(file))
    held = epoch(parse_eop(gap), leaps, "all", Decimal("61287.5"))
    assert held["ut1_reason"] == held["pm_reason"] == "missing_day"
    print(f"removed day: Astropy interpolates {oracle.ut1_utc(t).value:.10f} s; archive {held['ut1_reason']}")
