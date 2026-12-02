"""Find tangent planes from sampled flank coordinates, independently of the span equation."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from span_micrometer import Gear, plan


def support(g, k, beta):
    # Cartesian x on the outer flank of the end tooth, symmetric about the y axis.
    r = g.rb / math.cos(beta)
    s_ref = math.pi * g.m / 2 + 2 * g.x * g.m * math.tan(g.a) - g.thinning
    half_angle = s_ref / (2 * g.r) + math.tan(g.a) - g.a - (math.tan(beta) - beta)
    azimuth = (k - 1) * math.pi / g.z + half_angle
    return r * math.sin(azimuth), r


def flank_max(g, k):
    beta0, beta1 = [math.acos(g.rb / r) for r in g.active]
    grid = [beta0 + (beta1 - beta0) * i / 256 for i in range(257)]
    best = max(range(len(grid)), key=lambda j: support(g, k, grid[j])[0])
    if best in (0, 256):
        # Resolve maxima very near a grid endpoint via the local tangent sign.
        def direction(beta):
            step = 1e-7
            return support(g, k, beta + step)[0] - support(g, k, beta - step)[0]
        if direction(beta0) <= 0 or direction(beta1) >= 0:
            return None
    a, b = grid[max(best - 1, 0)], grid[min(best + 1, 256)]
    for _ in range(55):
        u, v = (2 * a + b) / 3, (a + 2 * b) / 3
        if support(g, k, u)[0] < support(g, k, v)[0]:
            a = u
        else:
            b = v
    x, r = support(g, k, (a + b) / 2)
    return 2 * x, r


def run():
    designs = accepted = excluded = 0
    max_w_error = max_r_error = 0
    for z in [18, 30, 64, 120]:
        for m in [.6, 1, 2.25, 4]:
            for deg in [14.5, 20, 25]:
                for x in [-.20, .15, .4]:
                    pitch_r = z * m / 2
                    rb = pitch_r * math.cos(math.radians(deg))
                    radii = [max(rb + .03 * m, pitch_r - .47 * m), pitch_r + .53 * m]
                    g = Gear(dict(order="coordinate oracle", instrument="ideal planes",
                                  type="external_spur", data_source="simulated", teeth=z,
                                  module_mm=m, pressure_angle_deg=deg, profile_shift=x,
                                  nominal_thinning_mm=.05 * m, active_radii_mm=radii))
                    p = plan(g)
                    feasible = []
                    for k in range(1, z // 2 + 1):
                        contact = flank_max(g, k)
                        if contact is None:
                            excluded += 1
                            continue
                        w, r = contact
                        feasible.append(k)
                        max_w_error = max(max_w_error, abs(w - g.width(k)))
                        max_r_error = max(max_r_error, abs(r - g.radius(w)))
                        accepted += 1
                    expected = [min(feasible), max(feasible)] if feasible else None
                    assert expected == p["usable_k_range"], (z, m, deg, x, expected, p)
                    designs += 1
    print(f"Cartesian sweep: {designs} designs; {accepted} interior tangencies; {excluded} endpoint exclusions.")
    print(f"Max |span error|={max_w_error:.10g} mm; max |contact radius error|={max_r_error:.10g} mm.")
    assert max_w_error < 2e-9 and max_r_error < 2e-5
    print("Every feasible integer interval matched the independently located interior support maxima.")


if __name__ == "__main__":
    run()
