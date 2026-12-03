"""Rectangular torsion, all lengths in mm unless otherwise marked."""
from dataclasses import asdict, dataclass, fields
import math

import numpy as np
from scipy.fft import dstn, idstn


@dataclass(frozen=True)
class Case:
    side_x_mm: float
    side_y_mm: float
    intervals_short: int
    length_mm: float
    shear_gpa: float
    torque_nm: float

    @classmethod
    def parse(cls, data):
        names = {f.name for f in fields(cls)}
        if not isinstance(data, dict) or set(data) != names:
            raise ValueError("输入必须恰含 " + ", ".join(sorted(names)))
        for key, value in data.items():
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{key} 必须是有限数")
        case = cls(**data)
        for key in ["side_x_mm", "side_y_mm", "length_mm", "shear_gpa"]:
            if not 1e-6 <= data[key] <= 1e7:
                raise ValueError(f"{key} 支持范围 [1e-6, 1e7]")
        if abs(case.torque_nm) > 1e12:
            raise ValueError("|torque_nm| 上限为 1e12")
        if type(case.intervals_short) is not int or not 2 <= case.intervals_short <= 1024:
            raise ValueError("intervals_short 必须为 2 到 1024 的整数")
        if (case.nx+1)*(case.ny+1) > 2_000_000:
            raise ValueError("请求网格超过 2,000,000 点；请降低分辨率或宽厚比")
        return case

    @property
    def short(self):
        return min(self.side_x_mm, self.side_y_mm)

    @property
    def long(self):
        return max(self.side_x_mm, self.side_y_mm)

    @property
    def nx(self):
        return round(self.side_x_mm/self.short*self.intervals_short)

    @property
    def ny(self):
        return round(self.side_y_mm/self.short*self.intervals_short)


def series_J(long, short, terms=128):
    """Return truncated J and a conservative upper bound on its truncation error."""
    ratio = long/short
    correction = math.fsum(math.tanh(k*math.pi*ratio/2)/k**5 for k in range(1,2*terms,2))
    prefactor = short**4*64/math.pi**5
    return long*short**3/3 - prefactor*correction, prefactor/(4*(2*terms-1)**4)


def solve_field(case):
    """Solve -L u=2 on a dimensionless rectangle by diagonalizing the discrete L."""
    nx, ny, short = case.nx, case.ny, case.short
    dx, dy = case.side_x_mm/(short*nx), case.side_y_mm/(short*ny)
    kx = np.arange(1,nx)
    ky = np.arange(1,ny)
    eig_x = 4*np.sin(np.pi*kx/(2*nx))**2/dx**2
    eig_y = 4*np.sin(np.pi*ky/(2*ny))**2/dy**2
    rhs = np.full((ny-1,nx-1), 2.0)
    modes = dstn(rhs, type=1, norm="ortho")
    u = np.pad(idstn(modes/(eig_y[:,None]+eig_x[None,:]), type=1, norm="ortho"), 1)
    center = u[1:-1,1:-1]
    minus_lap = ((2*center-u[1:-1,:-2]-u[1:-1,2:])/dx**2
                 + (2*center-u[:-2,1:-1]-u[2:,1:-1])/dy**2)
    residual = float(np.max(np.abs(minus_lap-2))/2)
    j_mm4 = float(2*np.sum(center)*dx*dy*short**4)
    return j_mm4, u*short**2, residual


def analyze(case, terms=128):
    j_fd, u_mm2, residual = solve_field(case)
    a, b = case.long, case.short
    j_ref, tail = series_J(a, b, terms)
    methods = {"series": j_ref, "finite_difference": j_fd, "thin_strip": a*b**3/3,
               "polar_area_moment": a*b*(a*a+b*b)/12}
    rows = {}
    for name, j in methods.items():
        # (GPa -> N/mm²) * (mm^4) / mm -> N mm/rad -> N m/rad.
        stiffness = case.shear_gpa*j/case.length_mm
        rows[name] = {"J_mm4": j, "beta": j/(a*b**3), "stiffness_Nm_per_rad": stiffness,
                      "twist_rad": case.torque_nm/stiffness, "J_relative_error": j/j_ref-1,
                      "twist_relative_error": j_ref/j-1 if case.torque_nm else None}
    report = {"case": asdict(case), "aspect_ratio": a/b, "nx_intervals": case.nx,
              "ny_intervals": case.ny, "series_terms": terms, "series_tail_bound_mm4": tail,
              "discrete_relative_residual_inf": residual, "methods": rows}
    return report, u_mm2


def crossing(ratios, evaluate, threshold, tolerance):
    """Find sampled downward crossings and bracket each with bisection."""
    brackets = []
    for lo, hi in zip(ratios, ratios[1:]):
        if evaluate(lo) > threshold >= evaluate(hi):
            a, b = lo, hi
            while b-a > tolerance:
                middle = (a+b)/2
                if evaluate(middle) > threshold:
                    a = middle
                else:
                    b = middle
            brackets.append({"sample_bracket": [lo,hi], "refined_bracket": [a,b]})
    return brackets
