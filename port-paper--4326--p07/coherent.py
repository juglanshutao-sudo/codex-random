"""Coherent two-port passivity check at a real common reference impedance."""
import csv
import math


def principal_wave(point):
    """Return the largest amplitude gain and a unit right singular vector."""
    raw = (point.s11, point.s12, point.s21, point.s22)
    scale = max(map(abs, raw))
    if scale == 0:
        return 0.0, 1+0j, 0j
    a, b, c, d = (x / scale for x in raw)
    # Hermitian Gram matrix of the input columns. Scale first to bound products.
    left = abs(a)**2 + abs(c)**2
    right = abs(b)**2 + abs(d)**2
    cross = a.conjugate()*b + c.conjugate()*d
    eigenvalue = (left + right + math.hypot(left-right, 2*abs(cross))) / 2
    sigma = math.sqrt(eigenvalue) * scale
    if not math.isfinite(sigma):
        raise ValueError(f"第 {point.line} 行：最大奇异值超出浮点范围")
    if not cross:
        return (sigma, 1+0j, 0j) if left >= right else (sigma, 0j, 1+0j)
    # Use the larger diagonal residual to avoid cancellation near a diagonal Gram matrix.
    if left >= right:
        x, y = complex(eigenvalue-right), cross.conjugate()
    else:
        x, y = cross, complex(eigenvalue-left)
    norm = math.hypot(abs(x), abs(y))
    return sigma, x/norm, y/norm


def write_check(folder, points, tolerance):
    limit = 1 + tolerance
    count = 0
    peak = None
    with (folder / "passivity.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_line","frequency_hz","sigma_max","limit","over_limit",
                         "a1_re","a1_im","a2_re","a2_im"])
        for point in points:
            sigma, x, y = principal_wave(point)
            exceed = sigma > limit
            writer.writerow([point.line,point.hz,sigma,limit,int(exceed),x.real,x.imag,y.real,y.imag])
            count += exceed
            if peak is None or sigma > peak[0]:
                peak = (sigma, point)
    value, p = peak
    return (f"相干双端激励复核使用最大奇异值上限 {limit:.12g}，"
            f"共 {count} 个频点越限。最大值 {value:.9g} 出现在 {p.hz:.12g} Hz（源行 {p.line}）。"
            "逐点单位入射波激励见 passivity.csv。")
