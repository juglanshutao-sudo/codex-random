"""Geometry, explicitly declared shared/fixed parameters, and independent checks."""
import math

from cif_input import AXES, TAGS, UNITS, number


def geometry(x):
    a, b, c, *angles = x
    if min(a, b, c) <= 0 or not all(0 < t < 180 for t in angles):
        raise ValueError("边长必须为正，角度须在 (0°,180°) 内")
    half = sum(angles)/2
    if half >= 180 or max(angles) >= half:
        raise ValueError("角度组合不构成正定的晶胞度量；复核角度和单位")
    # Stable factorization of det(G)/(abc)^2, in particular at skew angles.
    factors = [math.sin(math.radians(t)) for t in [half, *(half-t for t in angles)]]
    delta = 1.0 if angles == [90., 90., 90.] else 4*math.prod(factors)
    v = a*b*c*math.sqrt(delta)
    if not math.isfinite(v) or v <= 0:
        raise ValueError("晶胞体积超出可计算范围")
    cosines = [0.0 if t == 90 else math.cos(math.radians(t)) for t in angles]
    derivatives = [v/length for length in (a, b, c)]
    for i, t in enumerate(angles):
        # Derivatives in Å³ per degree. CIF s.u. stays in degrees.
        d = cosines[i] - cosines[(i+1)%3]*cosines[(i+2)%3]
        derivatives.append(v / delta * math.sin(math.radians(t))*d*math.pi/180)
    if not all(map(math.isfinite, derivatives)):
        raise ValueError("导数超出可计算范围")
    return v, dict(zip(AXES, derivatives))


def groups_for(model, fields):
    if not isinstance(model, dict) or set(model) - {"source", "fixed", "equal", "correlations"}:
        raise ValueError("模型允许 source、fixed、equal、correlations")
    if not isinstance(model.get("source"), str) or not model["source"].strip():
        raise ValueError("模型须用 source 记录约束声明的依据")
    fixed, equality = model.get("fixed", []), model.get("equal", [])
    if not isinstance(fixed, list) or not isinstance(equality, list):
        raise ValueError("fixed 与 equal 必须是数组")
    used = set()
    groups = []
    for group in [[t] for t in fixed] + equality:
        if (not isinstance(group, list) or not group or
                any(not isinstance(t, str) or t not in AXES for t in group)):
            raise ValueError("无效参数名；请使用 a,b,c,alpha,beta,gamma")
        if used.intersection(group) or len(set(group)) != len(group):
            raise ValueError("参数不得重复声明为固定量或出现在多个相等组")
        used.update(group)
        if group[0] in fixed:
            if fields[group[0]]['su'] not in (None, 0):
                raise ValueError(f"{group[0]} 有非零 s.u.，与固定声明冲突")
        elif len(group) < 2 or len({UNITS[k] for k in group}) != 1:
            raise ValueError("相等组至少包含两个同单位的参数")
        elif len({(fields[k]["value"], fields[k]["su"]) for k in group}) != 1:
            raise ValueError(f"相等组 {group} 的值或 s.u. 不一致，请核对原始记录")
        else:
            groups.append(group)
    return fixed, groups + [[k] for k in AXES if k not in used]


def cross_terms(model, terms):
    """Check the independent-parameter correlation matrix, including singular PSD."""
    pairs = model.get("correlations", [])
    if not isinstance(pairs, list):
        raise ValueError("correlations 应为 [参数一, 参数二, 相关系数] 的数组")
    free = {t["parameters"][0]: t for t in terms if not t.get("fixed")}
    names = list(free)
    count = len(names)
    r = [[float(i == j) for j in range(count)] for i in range(count)]
    seen = set()
    cross = []
    for item in pairs:
        if not isinstance(item, list) or len(item) != 3:
            raise ValueError("相关项格式应为 [参数一, 参数二, 相关系数]")
        a, b, rho = item
        if any(not isinstance(k, str) or k not in free for k in (a, b)):
            raise ValueError("相关项需用两个自由参数名；相等组用第一项代表")
        pair = tuple(sorted((a, b)))
        if a == b or pair in seen:
            raise ValueError("相关项不得自身相关或重复")
        if type(rho) not in (float, int) or not -1 <= rho <= 1:
            raise ValueError("相关系数须为 [-1,1] 内的数值")
        seen.add(pair)
        i, j = names.index(a), names.index(b)
        r[i][j] = r[j][i] = rho
        ta, tb = free[a], free[b]
        contribution = None
        if ta["su"] is not None and tb["su"] is not None:
            contribution = 2*rho*(ta["su"]*ta["derivative"])*(tb["su"]*tb["derivative"])
        cross.append(dict(parameters=[a, b], rho=rho, covariance_term_A6=contribution))
    # Symmetric diagonal pivoting keeps the pivot large even near a singular block.
    for k in range(count):
        pivot = max(range(k, count), key=lambda i: r[i][i])
        r[k], r[pivot] = r[pivot], r[k]
        for row in r:
            row[k], row[pivot] = row[pivot], row[k]
        if r[k][k] <= 1e-13:
            if max(abs(r[i][j]) for i in range(k, count) for j in range(k, count)) > 1e-12:
                raise ValueError("相关矩阵非半正定，请复核相关系数")
            break
        for i in range(k+1, count):
            for j in range(k+1, count):
                r[i][j] -= r[i][k]*r[k][j]/r[k][k]
    return cross


INDEPENDENT = {"source": "默认复核假设：六参独立，无固定量，未取得精修协方差"}


def read_fields(block):
    fields = {}
    for k, tag in TAGS.items():
        token = block.get(k)
        row = dict(tag=tag, unit=UNITS[k], raw=None, line=None, column=None,
                   value=None, su=None, state='absent')
        if token:
            row.update(raw=token.text, line=token.line, column=token.column)
            try:
                value, su = number(token.text)
            except ValueError as exc:
                raise ValueError(f"{tag} L{token.line}:{token.column} — {exc}") from exc
            state = {'?': 'unknown', '.': 'inapplicable'}.get(token.text, 'numeric')
            row.update(value=value, su=su, state=state)
        fields[k] = row
    return fields


def review(name, block, model=None):
    model = INDEPENDENT if model is None else model
    out = dict(block=name, model=model, status="incomplete")
    try:
        fields = out["fields"] = read_fields(block)
        fixed, groups = groups_for(model, fields)
        missing = [k for k in AXES if fields[k]['value'] is None]
        if missing:
            out["message"] = "缺少名义参数：" + ", ".join(missing)
            return out
        v, deriv = geometry([fields[k]["value"] for k in AXES])
        terms = []
        for group in groups:
            d = math.fsum(deriv[k] for k in group)
            su = fields[group[0]]["su"]
            terms.append(dict(parameters=group, derivative=d, unit="Å³/" + UNITS[group[0]],
                              su=su, variance_A6=None if su is None else (d*su)**2))
        for k in fixed:
            terms.append(dict(parameters=[k], derivative=deriv[k], unit="Å³/" + UNITS[k],
                              su=0.0, fixed=True, variance_A6=0.0))
        known = all(t["su"] is not None for t in terms)
        cross = cross_terms(model, terms)
        propagated = None
        if known:
            contributions = [t["variance_A6"] for t in terms] + [t["covariance_term_A6"] for t in cross]
            total = math.fsum(contributions)
            if total < -1e-12*math.fsum(map(abs, contributions)):
                raise ValueError("总方差为负，请复核相关模型")
            propagated = math.sqrt(max(0., total))
        reported = fields["volume"]["value"]
        if reported is not None and reported <= 0:
            raise ValueError("申报体积须为正；核对 _cell_volume")
        ratio = None if reported is None else reported/v
        check1 = dict(ratio=ratio, level="unknown" if ratio is None else
                      ("A" if ratio < .999 or ratio > 1.001 else "pass"))
        # CELLV02 uses the DECLARED volume in both its length and angle terms.
        # Relative to the derivative at Vcalc, the factors are Vrep/Vcalc (a,b,c)
        # and Vcalc/Vrep (angles). Symmetry covariance is not in this reference.
        ref_su = dsuv = None
        if known and ratio is not None:
            ref_su = math.hypot(*(deriv[k]*fields[k]["su"] *
                                  (ratio if k in AXES[:3] else 1/ratio)
                                  for k in AXES if k not in fixed))
            if fields["volume"]["su"] is not None:
                dsuv = abs(fields["volume"]["su"] - ref_su)
        level = ("unknown" if dsuv is None else "A" if dsuv > 8 else
                 "B" if dsuv > 4 else "C" if dsuv > 2 else "pass")
        if not all(math.isfinite(z) for z in (ratio, propagated, ref_su, dsuv) if z is not None):
            raise ValueError("传播结果超出计算范围")
        out.update(status="calculated", volume_A3=v, su_A3=propagated,
                   declared_minus_calculated_A3=None if reported is None else reported-v,
                   declared_su_minus_model_A3=None if propagated is None or fields["volume"]["su"] is None
                   else fields["volume"]["su"]-propagated, derivatives=deriv, variance_terms=terms, covariance_terms=cross,
                   CELLV01=check1, CELLV02=dict(independent_su_A3=ref_su, dsuv_A3=dsuv, level=level))
    except (ValueError, ArithmeticError) as exc:
        out.update(status="invalid", message=str(exc))
    return out
