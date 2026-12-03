"""Finite-planet comparison to the small-planet point-intensity approximation."""
from math import isfinite, sqrt
from reference import strip_reference
from transit import infer_uniform, measure, ring_depth


def small_planet_k(depth,b,u):
    intensity = 1-u+u*sqrt((1-b)*(1+b))
    return sqrt(depth*(1-u/3)/intensity)


def radius_interval(b,depth,half_ppm):
    if not isfinite(half_ppm) or not 0 <= half_ppm <= 1e6:
        raise ValueError('通量误差半宽必须是 0 至 1000000 ppm 的有限数')
    half = half_ppm*1e-6
    lo, hi = max(0.,depth-half), min(1.,depth+half)
    lower,upper = infer_uniform(b,lo),infer_uniform(b,hi)
    return dict(half_ppm=half_ppm,depth_low=lo,depth_high=hi,
                allowed_k_low=lower.low,allowed_k_high=upper.high,
                zero_compatible=(lo == 0.))


def small_planet_rows():
    for k in (.005,.01,.02,.04,.08,.12,.16,.24,.32):
        for u in (.3,.6,.9):
            for j in range(51):
                b = (1-k)*(j/50)
                d = ring_depth(b,k,u,256)
                est = small_planet_k(d,b,u)
                coarse = small_planet_k(ring_depth(b,k,u,64),b,u)
                independent = strip_reference(b,k,u) if j == 50 else None
                ref_k = None if independent is None else small_planet_k(independent,b,u)
                yield dict(k=k,b=b,u=u,chord_index=j,depth=d,point_intensity_k=est,
                           bias_pct=100*(est/k-1),target_pct=.5,
                           within_target=abs(est/k-1)<=.005,
                           coarse_minus_fine_pct=100*(coarse-est)/k,
                           strip_depth=independent,
                           ring_minus_strip_radius_pct=None if ref_k is None else 100*(est-ref_k)/k)


def small_summary(rows):
    for k,u in sorted({(r['k'],r['u']) for r in rows}):
        group = [r for r in rows if r['k']==k and r['u']==u]
        worst = max(group,key=lambda r:abs(r['bias_pct']))
        yield dict(k=k,u=u,chords=len(group),within_half_pct=sum(r['within_target'] for r in group),
                   worst_b=worst['b'],worst_bias_pct=worst['bias_pct'])


def precision_rows():
    for b in (0.,.97,1.05,1.075,1.079,1.08):
        row = measure(.08,b,.6,256)
        for half in (0.,1.,20.,100.):
            yield dict(k=.08,b=b,u=.6,depth=row['depth'],
                       mathematical_status=row['inference_status'],**radius_interval(b,row['depth'],half))
