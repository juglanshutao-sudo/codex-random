"""Exact kinematical structure factors for a quarter-grid motif, in conventional coordinates."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
import re

TRANSLATIONS = {
    "P": [(0, 0, 0)],
    "I": [(0, 0, 0), (2, 2, 2)],
    "F": [(0, 0, 0), (0, 2, 2), (2, 0, 2), (2, 2, 0)],
}
ROOTS = ((1, 0), (0, 1), (-1, 0), (0, -1))
MAX_INDEX = 10000
PATTERN = re.compile(r"[+-]?[0-9]{1,8}(?:/[0-9]{1,8})?\Z")


def rational(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"{field} 需要整数或分数，例如 1/4。")
    token = str(value).strip()
    if not PATTERN.fullmatch(token):
        raise ValueError(f"{field} 需要整数或分数，分子、分母最多 8 位。")
    try:
        return Fraction(token)
    except ZeroDivisionError as error:
        raise ValueError(f"{field} 的分母必须非零。") from error


def indices(values):
    if not isinstance(values, (list, tuple)) or len(values) != 3:
        raise ValueError("请输入三个 Miller 指数。")
    result = []
    for value in values:
        if isinstance(value, bool) or not re.fullmatch(r"[+-]?[0-9]{1,5}", str(value)):
            raise ValueError("Miller 指数须为整数。")
        if abs(int(value)) > MAX_INDEX:
            raise ValueError(f"Miller 指数绝对值上限为 {MAX_INDEX}。")
        result.append(int(value))
    return tuple(result)


@dataclass(frozen=True)
class Site:
    label: str
    quarters: tuple
    weight: Fraction


@dataclass(frozen=True)
class Cell:
    centering: str
    atoms: tuple


def parse_cell(data):
    if not isinstance(data, dict) or not isinstance(data.get("centering"), str) or data["centering"] not in TRANSLATIONS:
        raise ValueError("中心化方式可选 P、I、F。")
    rows = data.get("atoms")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24:
        raise ValueError("基元需包含 1 至 24 个点散射体。")
    sites = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not isinstance(row.get("xyz"), list) or len(row["xyz"]) != 3:
            raise ValueError(f"原子 {index} 需要三个分数坐标。")
        label = row.get("label", f"A{index}")
        if not isinstance(label, str) or not 1 <= len(label.strip()) <= 24:
            raise ValueError(f"原子 {index} 名称长度须为 1 至 24。")
        quarters = []
        for axis, value in zip("xyz", row["xyz"]):
            q = rational(value, f"{label} 的 {axis}") * 4
            if q.denominator != 1:
                raise ValueError(f"{label} 的 {axis} 须在四分之一晶胞网格上。")
            quarters.append(int(q) % 4)
        sites.append(Site(label.strip(), tuple(quarters), rational(row.get("weight"), f"{label} 的权重")))
    return Cell(data["centering"], tuple(sites))


def term(label, quarters, weight, hkl):
    residue = sum(i*q for i, q in zip(hkl, quarters)) % 4
    re_axis, im_axis = ROOTS[residue]
    return {"label": label, "xyz": [str(Fraction(q, 4)) for q in quarters],
            "weight": str(weight), "quarter_phase": residue,
            "value": [str(re_axis*weight), str(im_axis*weight)]}


def sum_terms(terms):
    return tuple(sum((Fraction(term["value"][i]) for term in terms), Fraction(0)) for i in (0, 1))


def reflection(cell, hkl):
    hkl = indices(hkl)
    cs = [term(f"t{i}", t, 1, hkl) for i, t in enumerate(TRANSLATIONS[cell.centering])]
    bs = [term(a.label, a.quarters, a.weight, hkl) for a in cell.atoms]
    a, b = sum_terms(cs)
    c, d = sum_terms(bs)
    real, imag = a*c-b*d, a*d+b*c
    centering_zero = a == b == 0
    motif_zero = c == d == 0
    cause = ("both" if centering_zero and motif_zero else "centering" if centering_zero
             else "motif" if motif_zero else "present")
    return {"hkl": list(hkl), "centering_terms": cs, "motif_terms": bs,
            "C": [str(a), str(b)], "B": [str(c), str(d)], "F": [str(real), str(imag)],
            "intensity": str(real**2 + imag**2), "cause": cause,
            "origin": hkl == (0, 0, 0)}


def section(cell, l_index, radius):
    indices([0, 0, l_index])
    if type(radius) is not int or not 1 <= radius <= 12:
        raise ValueError("截面半宽须为 1 至 12 的整数。")
    rows = []
    for k, h in product(range(radius, -radius-1, -1), range(-radius, radius+1)):
        point = reflection(cell, (h, k, l_index))
        rows.append({key: point[key] for key in ("hkl", "C", "B", "F", "intensity", "cause", "origin")})
    return rows


def contrast(cell, hkl, site, weight):
    """Change one site's real weight in an otherwise identical cell at fixed hkl."""
    if type(site) is not int or not 1 <= site <= len(cell.atoms):
        raise ValueError("对照原子序号超出已应用基元范围。")
    new_weight = rational(weight, "对照权重")
    old = cell.atoms[site-1]
    atoms = list(cell.atoms)
    atoms[site-1] = Site(old.label, old.quarters, new_weight)
    before = reflection(cell, hkl)
    after = reflection(Cell(cell.centering,tuple(atoms)), hkl)
    result = {"hkl": before["hkl"], "site": site, "label":old.label, "before_weight":str(old.weight),
              "after_weight":str(new_weight), "quarter_phase":before["motif_terms"][site-1]["quarter_phase"]}
    for name, probe in (("before",before), ("after",after)):
        result[name] = {key:probe[key] for key in ("origin","C","B","F","intensity","cause")}
    for factor in ("B","F"):
        result["delta_"+factor] = [str(Fraction(n)-Fraction(o)) for n,o in zip(after[factor],before[factor])]
    return result
