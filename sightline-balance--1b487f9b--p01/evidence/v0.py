"""Two-station sign/scale fixture recorded before building the experiment CLI."""
elev = [101.0, 101.4, 101.2]
for label, ds, slopes, delta, expected in (
    ("balanced", [(20, 20)]*2, [0.10, 0.05], 0, 0),
    ("route-constant", [(30, 10), (10, 30)], [0.10]*2, 0, 0),
    ("route-drift", [(30, 10), (10, 30)], [0.10, 0.05], 0, 1),
    ("direction", [(20, 20)]*2, [0.10, 0.05], 0.02, 0.8),
):
    height = elev[0]
    for i, ((b, f), c) in enumerate(zip(ds, slopes)):
        bs = 103 - elev[i] + (c + delta/2) * b / 1000
        fs = 103 - elev[i+1] + (c - delta/2) * f / 1000
        height += bs - fs
    err = (height-elev[-1])*1000
    assert abs(err-expected)<1e-6
    print(f"{label}: observed {err:+.8f} mm; expected {expected:+.8f} mm")
