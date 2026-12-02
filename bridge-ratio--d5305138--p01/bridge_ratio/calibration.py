"""Bounded joint gain/offset calibration of two voltage channels."""
import math
from decimal import Decimal, localcontext
import numpy as np
from scipy.stats import norm
from .model import Case
from .propagate import endpoint_band, probability_band

N_DRAW, N_REFERENCE = 131072, 524288

def budget(c,g,bx,by):
    gap=c.vin-c.vout
    levels=[c.rref,c.vin,c.vout]
    a,_,ei,eo=c.widths
    nominal=c.rref*c.vout/gap
    gradient=np.array([c.vout/gap,-nominal/gap,c.rref*c.vin/gap**2])
    load=np.array([[1,0,0,0,0],[0,c.vin*g+bx,by,1,0],[0,c.vout*g+bx,by,0,1]])
    var=np.array([a*a/(3 if c.laws[0]=="uniform" else 6),1/3,1/3,
                  ei*ei/(3 if c.laws[2]=="uniform" else 6),eo*eo/(3 if c.laws[3]=="uniform" else 6)])
    cov=(load*var)@load.T
    # Analytically cancel multiplicative sensitivity before squaring.
    coefficients=np.array([gradient[0],bx*c.rref/gap,by*c.rref/gap,gradient[1],gradient[2]])
    contributions=coefficients**2*var
    # Direct physical projection, retaining the large signed cross term.
    # Higher precision avoids losing the residual for nearly rank-one covariance.
    with localcontext() as ctx:
        ctx.prec=64
        def dec(value):
            return Decimal(str(value))
        rr,vi,vo=map(dec,levels)
        d=vi-vo
        grad=[vo/d,-rr*vo/d**2,rr*vi/d**2]
        lin=[[1,0,0,0,0],[0,vi*dec(g)+dec(bx),dec(by),1,0],[0,vo*dec(g)+dec(bx),dec(by),0,1]]
        physical=sum(grad[i]*grad[j]*sum(lin[i][k]*lin[j][k]*dec(var[k]) for k in range(5))
                     for i in range(3) for j in range(3))
    return dict(covariance=cov.tolist(),gradient=gradient.tolist(),nominal_ohm=nominal,
                variance_budget_ohm2=dict(zip(("rref","calibration_X","calibration_Y","vin","vout"),contributions)),
                gum_variance=float(sum(contributions)),physical_projection_variance=float(physical),
                naive_binary64_projection_variance=float(gradient@cov@gradient),
                diagonal_variance=float(sum(gradient**2*cov.diagonal())))

def evaluate(config):
    if not isinstance(config,dict):
        raise ValueError("expected a calibration case object")
    raw=dict(config)
    calib=raw.pop("calibration", {})
    if not isinstance(calib,dict) or set(calib)-{"gain_halfwidth","offset_scale_V","rho"}:
        raise ValueError("expected gain_halfwidth, offset_scale_V, rho")
    g,b,rho=(float(calib.get(key,0)) for key in ("gain_halfwidth","offset_scale_V","rho"))
    if not (0<=g<1 and b>=0 and math.isfinite(b) and -1<=rho<=1):
        raise ValueError("require gain_halfwidth in [0,1), finite offset_scale_V >=0, rho in [-1,1]")
    if isinstance(raw.get("errors"),dict) and "shared" in raw["errors"]:
        raise ValueError("use calibration.offset_scale_V for shared offset")
    c=Case.parse(raw)
    a,_,ei,eo=c.widths
    gap=c.vin-c.vout
    bx,by=b*rho,b*math.sqrt(1-rho*rho)
    gap_radius=g*gap+ei+eo
    output_radius=abs(c.vout*g+bx)+by+eo
    if gap_radius>=gap or output_radius>=c.vout:
        raise ValueError("affine calibration requires strictly positive denominator and Vout support")
    # Guard the direct physical-voltage reference against unresolved subtraction.
    if gap-gap_radius<=64*math.ulp(max(c.vin,c.vout+output_radius)) :
        raise ValueError("denominator support too close to floating-point resolution")
    result=budget(c,g,bx,by)
    nominal=result["nominal_ohm"]
    rng=np.random.default_rng(7321)
    x,y=rng.uniform(-1,1,(2,N_DRAW))
    def error(j):
        return c.widths[j]*(rng.uniform(-1,1,N_DRAW) if c.laws[j]=="uniform" else rng.triangular(-1,0,1,N_DRAW))
    resistor=c.rref+error(0)
    i,o=error(2),error(3)
    gain=1+g*x
    offset=bx*x+by*y
    observations=np.array([resistor,gain*c.vin+offset+i,gain*c.vout+offset+o])
    out=np.sort(resistor*(c.vout+(offset+o)/gain)/(gap+(i-o)/gain))
    limits={"mc":np.quantile(out,[.025,.975]).tolist()}
    for name,key in [("gum","gum_variance"),("diagonal","diagonal_variance")]:
        width=norm.ppf(.975)*math.sqrt(result[key])
        limits[name]=[nominal-width,nominal+width]
    uniforms=np.random.Generator(np.random.Philox(8821)).random((5,N_REFERENCE))
    def inverse(j,t):
        unit=2*t-1 if c.laws[j]=="uniform" else np.where(t<.5,np.sqrt(2*t)-1,1-np.sqrt(2*(1-t)))
        return c.widths[j]*unit
    xx,yy=2*uniforms[:2]-1
    ref_gain=1+g*xx
    ref_offset=b*(rho*xx+math.sqrt(1-rho**2)*yy)
    vi=ref_gain*c.vin+ref_offset+inverse(2,uniforms[2])
    vo=ref_gain*c.vout+ref_offset+inverse(3,uniforms[3])
    ref=(c.rref+inverse(0,uniforms[4]))*vo/(vi-vo)
    atom_error=float(np.max(np.abs(ref-nominal))) if not any((a,b,ei,eo)) else None
    if atom_error is not None:
        # Membership in a singleton is discontinuous in floating point.
        # Preserve the raw error before using the exact analytic atom.
        ref.fill(nominal)
    checks={}
    for name,(lo,hi) in limits.items():
        count=int(np.count_nonzero((ref>=lo)&(ref<=hi)))
        checks[name]=dict(count=count,mass=count/N_REFERENCE,band=probability_band(count,N_REFERENCE,.05/3))
    result.update(input=config,model="affine-calibration-v1",domain="bounded",invalid_probability=0,
                  gap_support_V=[gap-gap_radius,gap+gap_radius],output_support_V=[c.vout-output_radius,c.vout+output_radius],
                  mc_calls=N_DRAW,reference_calls=N_REFERENCE,seeds=[7321,8821],
                  gain_offset_covariance=g*b*rho/3,empirical_covariance=np.cov(observations).tolist(),
                  intervals_ohm=limits,endpoint_bands_ohm=[endpoint_band(out,p,.05/4) for p in (.025,.975)],
                  reference=checks,reference_quantiles_ohm=np.quantile(ref,[.025,.975]).tolist(),
                  reference_literal_atom_max_roundoff_ohm=atom_error)
    return result,out
