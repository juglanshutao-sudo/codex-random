"""Powder line synthesis and ordered peak assignment. Angles in degrees."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
import math

import gemmi


@dataclass
class Line:
    angle: float
    d: float
    intensity: float
    families: list

    @property
    def label(self):
        return " / ".join("(" + " ".join(map(str, hkl)) + ")" for hkl, _ in self.families)


def number(value, name):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} 必须是有限数")
    return result


def load_structure(path):
    block = gemmi.cif.read_file(str(path)).sole_block()
    required = [f"_cell_length_{x}" for x in "abc"] + [f"_cell_angle_{x}" for x in ("alpha", "beta", "gamma")]
    for key in required:
        value = gemmi.cif.as_number(block.find_value(key) or "?")
        if not math.isfinite(value) or value <= 0 or ("angle" in key and value >= 180):
            raise ValueError(f"{path.name} 晶胞无有效 {key}")
    for axis in "xyz":
        values = block.find_values("_atom_site_fract_" + axis)
        if not values or any(not math.isfinite(gemmi.cif.as_number(v)) for v in values):
            raise ValueError(f"{path.name} 分数坐标 {axis} 不完整")
    s = gemmi.make_small_structure_from_block(block)
    if not s.spacegroup or s.check_spacegroup() or not s.sites or not math.isfinite(s.cell.volume) or s.cell.volume <= 0:
        raise ValueError(f"{path.name} 空间群、晶胞或原子表缺失或不一致")
    for site in s.sites:
        if site.element.atomic_number == 0 or not 0 <= site.occ <= 1:
            raise ValueError(f"{site.label} 元素或占位无效")
    for occ in block.find_values("_atom_site_occupancy"):
        if not 0 <= gemmi.cif.as_number(occ) <= 1:
            raise ValueError(f"{path.name} 含未确定占位")
    s.change_occupancies_to_crystallographic()
    return s


def pattern(path, wavelength, low, high, floor, offset=0.0):
    s = load_structure(path)
    low, high = max(0, low-offset), min(179.999999, high-offset)
    if low >= high:
        return []
    dmin = wavelength / (2 * math.sin(math.radians(high / 2)))
    dmax = wavelength / (2 * math.sin(math.radians(low / 2))) if low else 0
    if math.prod(2 * math.ceil(a / dmin) + 1 for a in s.cell.parameters[:3]) > 4_000_000:
        raise ValueError("倒易点枚举过大，请缩小角域或使用更小晶胞")
    sf = gemmi.StructureFactorCalculatorX(s.cell)
    ops = s.spacegroup.operations()
    raw = []
    for hkl in gemmi.make_miller_array(s.cell, s.spacegroup, dmin, dmax, unique=True):
        hkl = tuple(int(i) for i in hkl)
        d = s.cell.calculate_d(hkl)
        theta = math.asin(min(1., wavelength / (2 * d)))
        orbit = {tuple(op.apply_to_hkl(hkl)) for op in ops.sym_ops}
        orbit |= {tuple(-n for n in h) for h in orbit}
        representative = max(orbit, key=lambda h: (sum(x >= 0 for x in h), h))
        amplitude = abs(sf.calculate_sf_from_small_structure(s, hkl))
        if amplitude < 1e-7:
            continue
        lp = (1 + math.cos(2*theta)**2) / (math.sin(theta)**2 * math.cos(theta))
        intensity = len(orbit) * amplitude**2 * lp
        raw.append((math.degrees(2 * theta) + offset, d, intensity, representative, len(orbit)))
    lines = []
    for angle, d, intensity, hkl, size in sorted(raw):
        if lines and angle - lines[-1].angle < 1e-5:
            lines[-1].intensity += intensity
            lines[-1].families.append((hkl, size))
        else:
            lines.append(Line(angle, d, intensity, [(hkl, size)]))
    maximum = max((p.intensity for p in lines), default=1.)
    for p in lines:
        p.intensity *= 100 / maximum
    return [p for p in lines if p.intensity >= floor]


def match(observed, predicted, tolerance):
    """Longest increasing chain on compatible edges, then smallest sum |residual|.

    Fenwick prefix query for a line j sees only indices strictly below j.
    Delaying updates until the entire observed row is processed prevents reuse.
    """
    tree = [0] * (len(predicted) + 1)
    # (matched count, negative sum absolute residual, observed index, predicted index, parent)
    nodes = [(0, 0., -1, -1, 0)]

    def better(a, b):
        return a if nodes[a][:2] >= nodes[b][:2] else b

    def prefix(end):
        best = 0
        while end:
            best = better(best, tree[end])
            end -= end & -end
        return best

    selected = {}
    compatible = []
    for i, x in enumerate(observed):
        candidates = range(bisect_left(predicted, x - tolerance - 1e-10),
                           bisect_right(predicted, x + tolerance + 1e-10))
        compatible.append(list(candidates))
        pending = []
        for j in candidates:
            prior = prefix(j)
            nodes.append((nodes[prior][0] + 1, nodes[prior][1] - abs(x-predicted[j]), i, j, prior))
            pending.append((j+1, len(nodes)-1))
        for k, idx in pending:
            while k < len(tree):
                tree[k] = better(tree[k], idx)
                k += k & -k
    idx = prefix(len(predicted))
    while idx:
        _, _, i, j, idx = nodes[idx]
        selected[i] = j
    return selected, compatible
