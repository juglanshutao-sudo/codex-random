"""One-pair sensitivity with all other model correlations held fixed."""
from decimal import Decimal, localcontext
from fractions import Fraction
import math

from cif_input import NUMBER


def admissible_pair(matrix, a, b):
    """Exact rational Schur elimination. Last two axes are the requested pair."""
    order = [i for i in range(len(matrix)) if i not in (a, b)] + [a, b]
    r = [[matrix[i][j] for j in order] for i in order]
    while len(r) > 2:
        d = r[0][0]
        if d < 0 or (d == 0 and any(r[0][1:])):
            raise ValueError("背景相关系数不能组成半正定矩阵，请核对原模型")
        col = r[0][1:]
        r = [row[1:] for row in r[1:]]
        if d:
            r = [[entry-col[i]*col[j]/d for j,entry in enumerate(row)]
                 for i,row in enumerate(r)]
    var_a, var_b = r[0][0], r[1][1]
    radius2 = var_a*var_b
    if min(var_a, var_b) < 0 or r[0][1]**2 > radius2:
        raise ValueError("原模型相关矩阵未通过精确半正定检查，请核对系数")
    return matrix[a][b]-r[0][1], radius2


def decimal_value(q):
    return Decimal(q.numerator)/Decimal(q.denominator)


def vary_pair(report, pair):
    terms = [t for t in report['variance_terms'] if not t.get('fixed')]
    names = [t['parameters'][0] for t in terms]
    if len(pair) != 2 or len(set(pair)) != 2 or any(k not in names for k in pair):
        raise ValueError("选两个不同自由参数；相等组取首项。可选：" + ", ".join(names))
    a, b = [names.index(k) for k in pair]
    matrix = [[Fraction(i == j) for j in range(len(names))] for i in range(len(names))]
    for x in report['covariance_terms']:
        i, j = map(names.index, x['parameters'])
        matrix[i][j] = matrix[j][i] = Fraction(str(x['rho']))
    center, radius2 = admissible_pair(matrix, a, b)
    with localcontext() as ctx:
        ctx.prec = 80
        radius = decimal_value(radius2).sqrt()
        mid = decimal_value(center)
        rho_min, rho_max = mid-radius, mid+radius
        out = dict(pair=pair, parameter_order=names, baseline_matrix=[[float(x) for x in row] for row in matrix],
                   condition="其他自由参数间的相关系数、各边际 s.u.、相等组和固定量均按当前模型保持",
                   rho_interval=[float(rho_min),float(rho_max)], status="unknown",
                   su_interval_A3=None, required_rho=None, declared_within=None)
        missing = [k for k,t in zip(names,terms) if t['su'] is None]
        if missing:
            out['message'] = "缺少自由参数 s.u.：" + ", ".join(missing)
            return out
        # Treat the computed signed sensitivities as inputs to the linear model.
        w = [Fraction(str(t['derivative']))*Fraction(str(t['su'])) for t in terms]
        slope = 2*w[a]*w[b]
        base = sum(w[i]*w[j]*matrix[i][j] for i in range(len(w)) for j in range(len(w))) - slope*matrix[a][b]
        constant = decimal_value(base + slope*center)
        spread = abs(decimal_value(slope))*radius
        # For nearly cancelling terms, rationalize constant-spread to retain precision.
        high = constant + spread
        low = decimal_value((base+slope*center)**2 - slope*slope*radius2)/high if high else Decimal(0)
        out.update(status="calculated", variance_intercept_A6=float(base),
                   variance_slope_A6=float(slope), su_interval_A3=[float(low.sqrt()),float(high.sqrt())])
        declared = report['fields']['volume']['su']
        if declared is None:
            out['message'] = "申报体积缺 s.u.，可复核区间，无法反求相关系数"
            return out
        # A CIF token carries the place of its last printed digit.  Keep this
        # conditional rounding check distinct from the exact-number comparison.
        mantissa, exp, digits = NUMBER.fullmatch(report['fields']['volume']['raw']).groups()
        quantum = Fraction(10)**(int(exp or 0)-len(mantissa.partition('.')[2]))
        printed = int(digits)*quantum
        lo_su, hi_su = max(0, printed-quantum/2), printed+quantum/2
        baseline_var = base + slope*matrix[a][b]
        band = dict(assumption="申报 s.u. 按 CIF 末位就近舍入，闭区间含中点",
                    baseline_matches=lo_su**2 <= baseline_var <= hi_su**2,
                    rho_interval=None)
        if slope:
            band_lo, band_hi = sorted((decimal_value((q*q-base)/slope) for q in (lo_su,hi_su)))
            left, right = max(rho_min, band_lo), min(rho_max, band_hi)
            if left <= right:
                band['rho_interval'] = [float(left),float(right)]
            need = (printed**2-base)/slope
            in_range = (need-center)**2 <= radius2
            # An extremely small sensitivity can require an unrepresentably large correlation.
            needed_decimal = decimal_value(need)
            approx = float(needed_decimal)
            out.update(required_rho=approx if math.isfinite(approx) else format(needed_decimal,'.8E'),
                       declared_within=in_range)
        else:
            out['declared_within'] = printed**2 == base
            if band['baseline_matches']:
                band['rho_interval'] = list(out['rho_interval'])
            out['message'] = "该对至少一项的一阶灵敏度或 s.u. 为零，体积方差无法辨识此相关系数"
        out["rounding"] = band
        return out
