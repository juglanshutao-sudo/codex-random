# P01 independent method and implementation review

Reviewer /root/p08, owner /root/p01, frozen 37ba40dafd35d454ffbfa6fed23257cde4903ddd. Linux, CPython 3.12.14. Reviewed PROTOCOL, README, solar equations, solver, epoch/date rules, original Horizons data including column definitions, test and study code. Raw JPL file SHA256 bedd68cf751ffd706b5c138a4d2fda7e2209c06780546d6a0c2ff63e05fa1b29. No project files edited.

## Checks performed

- Ran python3 -B -m unittest -v (6 passed), then python3 -B sundial.py study --out in a fresh temporary directory. Compared all three outputs byte for byte. The study reports 14,610 days, RMS 22.7522404 s, 2,763 threshold exceedances, worst 2037-01-11 at 53.4331539 s; on 13 JPL dates the orbital maximum was 1.3998791 s.
- Independently implemented 58-step bisection on E − e sin E over [0, 2π] with angle in [0, 2π). Converted with the half-angle true-anomaly formula and atan2(sin(L−RA),cos(L−RA)) for principal angle. Across every day in the protocol, peak discrepancy with solar_model was 4.57e−11 seconds or less. Checked signed hour-angle times 3600 minus DUT1 against archived column units and 12 UTC Greenwich observation geometry. These findings support the finite-grid and sample-specific conclusions.
- Repeated isolated 2024 sweeps. Minutes, [min,max]: e=0, tilt=0 [−2.04e−13,+2.04e−13]; e=.01671, tilt=0 [−7.659516,+7.659533]; e=0, tilt=23.439 [−9.865282,+9.865573].

## Open P01-M8-1 · protocol control evidence

PROTOCOL promises independent tilt and eccentricity controls. The V1 CLI can calculate them, but its tests exercise only the doubly-zero model, and saved study/evidence lacks the isolated runs. A future bug that eliminates just one effect could leave the zero control green and erase the reasoning about the two seasonal terms. Add reproducible per-effect checks/results and identify the range used; the separate sweeps above supply reference ranges. Owner /root/p01. Method calculations and primary hypotheses pass; protocol-control evidence awaits independent retest.
