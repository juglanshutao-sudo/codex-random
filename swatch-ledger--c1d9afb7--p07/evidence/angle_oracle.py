"""Regenerate reference fixtures with mpmath 1.3; production has no dependencies."""
import csv
import math
import sys

import mpmath as mp

mp.mp.dps = 85


def high_precision(a1, b1, a2, b2):
    a1, b1, a2, b2 = map(mp.mpf, (a1, b1, a2, b2))
    cbar = (abs(mp.mpc(a1, b1)) + abs(mp.mpc(a2, b2))) / 2
    g = (1 - mp.sqrt(cbar**7 / (cbar**7 + 25**7))) / 2
    z1, z2 = mp.mpc((1 + g) * a1, b1), mp.mpc((1 + g) * a2, b2)
    c1, c2 = abs(z1), abs(z2)
    h1, h2 = (mp.degrees(mp.arg(z)) % 360 for z in (z1, z2))
    raw = h2 - h1
    # Analytical tie in these fixtures. The smallest nonzero offset in the
    # selected inputs is 2e-15 degrees, versus <1e-80 rounding at this precision.
    if mp.almosteq(abs(raw), 180):
        raw = mp.sign(raw) * 180
    delta_h = raw
    mean_h = (h1 + h2) / 2
    if abs(raw) > 180:
        delta_h -= mp.sign(raw) * 360
        mean_h += 180 if h1 + h2 < 360 else -180
    cbar = (c1 + c2) / 2
    def cosd(x):
        return mp.cos(mp.radians(x))
    shape = (1 - mp.mpf(".17") * cosd(mean_h - 30) + mp.mpf(".24") * cosd(2 * mean_h)
             + mp.mpf(".32") * cosd(3 * mean_h + 6) - mp.mpf(".20") * cosd(4 * mean_h - 63))
    chroma = (c2 - c1) / (1 + mp.mpf(".045") * cbar)
    hue = 2 * mp.sqrt(c1 * c2) * mp.sin(mp.radians(delta_h / 2)) / (1 + mp.mpf(".015") * cbar * shape)
    rt = -2 * mp.sqrt(cbar**7 / (cbar**7 + 25**7)) * mp.sin(
        mp.radians(60 * mp.exp(-((mean_h - 275) / 25)**2)))
    return abs(raw) - 180, mp.sqrt(chroma**2 + hue**2 + rt * chroma * hue)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["a1", "b1", "a2", "b2", "abs_gap_minus_180_deg", "delta_e_00"])
    for a1, b1, a2, centre in [(-40., 20., 40., -20.), (12., 31., -24., -62.)]:
        for b2 in (centre-1e-13, math.nextafter(centre, -math.inf), centre,
                   math.nextafter(centre, math.inf), centre+1e-13):
            gap, value = high_precision(a1, b1, a2, b2)
            writer.writerow([a1, b1, a2, b2, mp.nstr(gap, 23), mp.nstr(value, 34)])
