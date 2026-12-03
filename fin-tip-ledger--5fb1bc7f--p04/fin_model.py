"""Constant-section fin models in SI units. No third-party dependencies."""
from dataclasses import asdict, dataclass
from math import exp, expm1, fsum, isfinite, pi, sqrt, tanh


@dataclass(frozen=True)
class Case:
    length_m: float
    k_W_mK: float
    h_side_W_m2K: float
    h_tip_W_m2K: float
    T_base_K: float
    T_air_K: float
    cells: int
    shape: str
    diameter_m: float = 0
    width_m: float = 0
    thickness_m: float = 0

    @classmethod
    def parse(cls, record):
        if not isinstance(record, dict):
            raise ValueError("算例必须为 JSON 对象")
        shape = record.get("shape")
        dims = {"circular": {"diameter_m"}, "rectangular": {"width_m", "thickness_m"}}
        if not isinstance(shape, str) or shape not in dims:
            raise ValueError("shape 可取 circular 或 rectangular")
        keys = {"length_m", "k_W_mK", "h_side_W_m2K", "h_tip_W_m2K", "T_base_K", "T_air_K", "cells", "shape"} | dims[shape]
        if record.keys() != keys:
            raise ValueError(f"缺少字段 {sorted(keys-record.keys())}，额外字段 {sorted(record.keys()-keys)}")
        if type(record["cells"]) is not int or not 1 <= record["cells"] <= 100000:
            raise ValueError("cells 必须是 1 至 100000 的整数")
        for key in keys - {"shape", "cells"}:
            x = record[key]
            if type(x) not in (int, float) or not isfinite(x):
                raise ValueError(f"{key} 必须是有限数值")
            if key in {"h_side_W_m2K","h_tip_W_m2K","T_base_K","T_air_K"}:
                if x < 0:
                    raise ValueError(f"{key} 必须非负")
            elif x <= 0:
                raise ValueError(f"{key} 必须为正")
        return cls(**record)

    def input_record(self):
        exclude = {"width_m", "thickness_m"} if self.shape == "circular" else {"diameter_m"}
        return {k:v for k,v in asdict(self).items() if k not in exclude}

    @property
    def section(self):
        if self.shape == "circular":
            return (pi*self.diameter_m**2/4, pi*self.diameter_m)
        return (self.width_m*self.thickness_m, 2*(self.width_m+self.thickness_m))


def series(g, h):
    """Conductance of two positive resistances in series, incl. open circuit."""
    if g > h:
        return h/(1+h/g)
    return g/(1+g/h) if h else 0.0


class Exact:
    """Analytical Robin base conductance and normalized temperature field."""
    def __init__(self, axial, lateral, tip, length):
        self.axial, self.tip, self.length = axial, tip, length
        self.m = sqrt(lateral/axial)
        if lateral == 0:
            self.inlet = series(axial/length, tip)
            return
        self.characteristic = axial*self.m
        # Scale both coefficients before evaluating hyperbolic ratios.
        scale = max(self.characteristic, tip)
        self.a, self.b = self.characteristic/scale, tip/scale
        t = tanh(self.m*length)
        self.inlet = self.characteristic*(self.a*t+self.b)/(self.a+self.b*t)

    def ratio(self, x):
        if self.m == 0:
            # Include the exact end fraction to avoid 1 - nearly 1 cancellation.
            g = self.axial/self.length
            at_tip = g/(g+self.tip)
            return (self.length-x)/self.length + (x/self.length)*at_tip
        def factor(z):
            return self.a*(1+exp(-2*z)) + self.b*(-expm1(-2*z))
        return exp(-self.m*x)*factor(self.m*(self.length-x))/factor(self.m*self.length)


def finite_volume(c, area, perimeter):
    """Condense the dimensional tridiagonal balance backwards, recover temperatures forwards."""
    n, dx = c.cells, c.length_m/c.cells
    axial = c.k_W_mK*area/dx
    side = c.h_side_W_m2K*perimeter*dx
    surface = c.h_tip_W_m2K*area
    end = series(2*axial, surface)
    loads = [0.0]*n
    loads[-1] = side+end
    for i in range(n-2, -1, -1):
        loads[i] = side + series(axial, loads[i+1])
    delta = c.T_base_K-c.T_air_K
    base_flux = series(2*axial, loads[0])*delta
    theta = delta
    centers = []
    for i, load in enumerate(loads):
        g = 2*axial if i == 0 else axial
        theta *= g/(g+load)
        centers.append(theta)
    tip_theta = theta*(2*axial/(2*axial+surface))
    return centers, tip_theta, base_flux, side*fsum(centers), surface*tip_theta


def rel(value, reference):
    return (value-reference)/reference if reference else None


def compute(c, profile=True):
    area, perimeter = c.section
    axial = c.k_W_mK*area
    side, tip = c.h_side_W_m2K*perimeter, c.h_tip_W_m2K*area
    length, delta = c.length_m, c.T_base_K-c.T_air_K
    robin = Exact(axial, side, tip, length)
    ad = Exact(axial, side, 0, length)
    corrected = Exact(axial, side, 0, length+area/perimeter)
    states, tip_state, q_fv, q_side, q_tip = finite_volume(c, area, perimeter)
    q, q_ad, q_cor = [m.inlet*delta for m in (robin, ad, corrected)]
    residual = fsum([q_fv, -q_side, -q_tip])
    row = dict(cells=c.cells, mL=robin.m*length, Bi_side=c.h_side_W_m2K*area/(c.k_W_mK*perimeter),
               tip_to_side_h=c.h_tip_W_m2K/c.h_side_W_m2K if side else None,
               q_robin_W=q, q_adiabatic_W=q_ad, q_corrected_W=q_cor, q_fvm_W=q_fv,
               err_adiabatic=rel(q_ad,q), err_corrected=rel(q_cor,q), err_fvm=rel(q_fv,q),
               q_fvm_side_W=q_side, q_fvm_tip_W=q_tip, balance_W=residual,
               balance_abs_fraction=abs(residual/q_fv) if q_fv else None)
    points = []
    if profile:
        for i, theta in enumerate([delta, *states, tip_state]):
            x = 0 if i == 0 else length if i == c.cells+1 else length*((i-.5)/c.cells)
            ref = robin.ratio(x)*delta
            points.append(dict(location="base" if i==0 else "tip" if i==c.cells+1 else "cell",
                               x_m=x, T_robin_K=c.T_air_K+ref, T_fvm_K=c.T_air_K+theta,
                               T_adiabatic_K=c.T_air_K+ad.ratio(x)*delta,
                               T_corrected_K=c.T_air_K+corrected.ratio(x)*delta,
                               fvm_minus_robin_K=theta-ref))
    for item in [row, *points]:
        if any(isinstance(v, float) and not isfinite(v) for v in item.values()):
            raise ValueError("派生结果超出浮点运算范围")
    return row, points
