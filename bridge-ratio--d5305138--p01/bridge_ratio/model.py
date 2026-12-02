"""Divider model with additive bounded latent sources."""
from dataclasses import dataclass
from decimal import Decimal
import math
import numpy as np

SOURCES = ("rref", "shared", "vin", "vout")
LOAD = np.array([[1,0,0,0],[0,1,1,0],[0,1,0,1]], dtype=float)

@dataclass(frozen=True)
class Case:
    rref: float
    vin: float
    vout: float
    widths: tuple
    laws: tuple

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict) or set(raw)-{"rref","vin","vout","errors"}:
            raise ValueError("expected rref, vin, vout and optional errors")
        v = [float(raw[k]) for k in ("rref","vin","vout")]
        err = raw.get("errors", {})
        if not isinstance(err, dict) or set(err)-set(SOURCES):
            raise ValueError("unknown error source")
        w, laws = [], []
        for k in SOURCES:
            e = err.get(k, {})
            if not isinstance(e, dict) or set(e)-{"halfwidth","distribution"}:
                raise ValueError("expected halfwidth and distribution for "+k)
            a, law = float(e.get("halfwidth",0)), e.get("distribution","uniform")
            if not math.isfinite(a) or a < 0 or law not in ("uniform","triangular"):
                raise ValueError("invalid error halfwidth/distribution for "+k)
            w.append(a)
            laws.append(law)
        if not all(map(math.isfinite,v)) or v[0]<=w[0] or v[2]<=w[1]+w[3] or v[1]<=v[2]:
            raise ValueError("require positive Rref/Vout supports and nominal Vin > Vout")
        return cls(*v,tuple(w),tuple(laws))

def analyze(c):
    var = np.array([a*a/(3 if law=="uniform" else 6) for a,law in zip(c.widths,c.laws)])
    cov = (LOAD*var) @ LOAD.T
    if np.linalg.eigvalsh(cov).min() < -1e-12*max(1,max(var)):
        raise ValueError("non-PSD input covariance")
    gap = c.vin-c.vout
    nominal = c.rref*c.vout/gap
    g = np.array([c.vout/gap,-nominal/gap,c.rref*c.vin/gap**2])
    # Closed form common sensitivity avoids subtracting large opposite terms.
    latent = np.array([g[0],c.rref/gap,g[1],g[2]])
    budget = var * latent**2
    d = Decimal(str(c.vin))-Decimal(str(c.vout))
    h = Decimal(str(c.widths[2]))+Decimal(str(c.widths[3]))
    domain = "bounded" if d>h else "touch" if d==h else "crossing"
    order = sum(1 if c.laws[i]=="uniform" else 2 for i in (2,3) if c.widths[i])
    return dict(nominal_ohm=nominal,gap_support_V=[float(d-h),float(d+h)],domain=domain,
                mean_exists=domain=="bounded" or (domain=="touch" and order>1),
                variance_exists=domain=="bounded" or (domain=="touch" and order>2),
                covariance=cov.tolist(),gradient=g.tolist(),gum_u_ohm=np.sqrt(sum(budget)),
                diagonal_u_ohm=np.sqrt(sum(g**2*np.diag(cov))),
                latent_variance_budget=dict(zip(SOURCES,budget)),covariance_cross_term=2*g[1]*g[2]*cov[1,2])

def draw(c,rng,n):
    z = [a*(rng.uniform(-1,1,n) if law=="uniform" else rng.triangular(-1,0,1,n))
         for a,law in zip(c.widths,c.laws)]
    rr,vi,vo = c.rref+z[0],c.vin+z[1]+z[2],c.vout+z[1]+z[3]
    d = c.vin-c.vout+z[2]-z[3]
    good = d>0
    return rr[good]*vo[good]/d[good],np.column_stack([rr,vi,vo])
