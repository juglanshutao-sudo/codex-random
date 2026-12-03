"""Continuous equivalent-tip and equal-accuracy ratios for a uniform fin."""
from dataclasses import dataclass, replace
from math import isfinite, sqrt, tanh

from fin_model import compute


@dataclass(frozen=True)
class TipBoundary:
    M: float
    s: float
    t: float
    u: float
    rho_equal_flux: float
    rho_equal_accuracy: float

    @classmethod
    def from_case(cls, case):
        if case.h_side_W_m2K == 0:
            raise ValueError("尖端系数比需要正侧面对流系数")
        if case.T_base_K == case.T_air_K:
            raise ValueError("等温时热流为零，无法定义热流相对误差")
        area, perimeter = case.section
        lateral = case.h_side_W_m2K*perimeter
        M = case.length_m*sqrt(lateral/(case.k_W_mK*area))
        s = sqrt(case.h_side_W_m2K*area/(case.k_W_mK*perimeter))
        if not all(isfinite(x) and x > 0 for x in (M,s)):
            raise ValueError("无量纲尺度超出浮点范围")
        t, u = tanh(M), tanh(s)
        exact = u/s
        tie = exact/(2+t*u)
        return cls(M, s, t, u, exact, tie)

    def classify(self, rho):
        if rho == self.rho_equal_flux:
            bias = "equal"
        else:
            bias = "magnitude_high" if rho < self.rho_equal_flux else "magnitude_low"
        if rho == self.rho_equal_accuracy:
            closer = "tie"
        else:
            closer = "adiabatic" if rho < self.rho_equal_accuracy else "corrected"
        return dict(corrected_bias=bias, lower_absolute_error=closer)

    def report(self, case):
        rho = case.h_tip_W_m2K/case.h_side_W_m2K
        return dict(mL=self.M, Bi_side=self.s**2, rho_equal_flux=self.rho_equal_flux,
                    rho_equal_accuracy=self.rho_equal_accuracy, input_rho=rho, **self.classify(rho))


def probe(case, label, position, rho):
    changed = replace(case, h_tip_W_m2K=case.h_side_W_m2K*rho)
    row, _ = compute(changed, profile=False)
    return dict(boundary=label, position=position, tip_to_side_h=rho,
                h_tip_W_m2K=changed.h_tip_W_m2K, q_robin_W=row["q_robin_W"],
                q_adiabatic_W=row["q_adiabatic_W"], q_corrected_W=row["q_corrected_W"],
                err_adiabatic=row["err_adiabatic"], err_corrected=row["err_corrected"])


def boundary_witnesses(case, model):
    rows = []
    for label, root in (("equal_accuracy", model.rho_equal_accuracy), ("equal_flux", model.rho_equal_flux)):
        for position, ratio in (("below",root*.999),("at",root),("above",root*1.001)):
            rows.append(probe(case,label,position,ratio))
    return rows
