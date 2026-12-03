"""A through dovetail in the shared width / pin-thickness section (millimetres)."""
from dataclasses import dataclass, fields
import hashlib
import json
import math


@dataclass(frozen=True)
class Stock:
    width: float
    tail_thickness: float
    pin_thickness: float
    edge_a: float
    edge_b: float
    angle_deg: float
    chisel: float
    root_ratio: float = 2.0

    @classmethod
    def load(cls, values):
        if not isinstance(values, dict):
            raise ValueError("输入应为尺寸 JSON 对象")
        expected = {f.name for f in fields(cls)}
        missing = expected - {"root_ratio"} - values.keys()
        unknown = values.keys() - expected
        if missing or unknown:
            raise ValueError(f"缺少参数 {sorted(missing)}，未知参数 {sorted(unknown)}")
        limits = dict(width=(10, 250), tail_thickness=(2, 32), pin_thickness=(2, 32),
                      edge_a=(0.5, 249), edge_b=(0.5, 249), angle_deg=(1, 30),
                      chisel=(0.5, 80), root_ratio=(0.25, 8))
        clean = {}
        for name, (lo, hi) in limits.items():
            v = values.get(name, 2.0)
            if type(v) not in (float, int) or not math.isfinite(v) or not lo <= v <= hi:
                raise ValueError(f"{name} 必须为 {lo} 至 {hi} 的有限数值")
            clean[name] = float(v)
        return cls(**clean)


def assess(s, count):
    run = s.pin_thickness * math.tan(math.radians(s.angle_deg))
    free = s.width - s.edge_a - s.edge_b - 2*count*run
    interior = free / (count*s.root_ratio + count-1) if count > 1 else None
    root_tail = free if interior is None else interior*s.root_ratio
    tip_tail = root_tail + 2*run
    pitch = tip_tail + (interior or 0)
    checks = {"A边半针 / 尾板端面": s.edge_a, "B边半针 / 尾板端面": s.edge_b,
              "尾根 / 针板内面": root_tail}
    if interior is not None:
        checks["内针 / 尾板端面"] = interior
    issues = [f"{name} {value:.3f} < 凿宽 {s.chisel:.3f} mm" for name,value in checks.items()
              if value + 1e-9 < s.chisel]
    return dict(count=count, pitch=pitch, tip_tail=tip_tail, root_tail=root_tail,
                pin_outer=interior, pin_inner=None if interior is None else interior+2*run,
                edge_a_root=s.edge_a+run, edge_b_root=s.edge_b+run,
                run=run, checks=checks, issues=issues, minimum=min(checks.values()))


def candidates(s):
    count = 1
    while True:
        row = assess(s, count)
        yield row
        if row["issues"]:
            return
        count += 1


def layout(s, row):
    n, pitch, width = row["count"], row["pitch"], s.width
    left = [s.edge_a + j*pitch for j in range(n)]
    right = [width-s.edge_b - j*pitch for j in range(n)]
    ends = [0.]
    for a,b in zip(left, reversed(right)):
        ends.extend((a,b))
    ends.append(width)
    run = row["run"]
    roots = [0., *[x + (run if k % 2 == 0 else -run)
                    for k,x in enumerate(ends[1:-1])], width]
    key = json.dumps([s.__dict__, n], sort_keys=True).encode()
    return dict(id=hashlib.sha256(key).hexdigest()[:8].upper(), stock=s.__dict__,
                selected=row, from_a=left, from_b=right,
                step_last_a=s.edge_a+n*pitch, step_last_b=width-s.edge_b-n*pitch,
                tip=ends, root=roots,
                pin_outer_from_b=[width-x for x in reversed(ends)],
                pin_inner_from_b=[width-x for x in reversed(roots)])
