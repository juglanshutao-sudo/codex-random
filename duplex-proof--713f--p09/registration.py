"""A4, portrait. Coordinates and displacements in millimetres, x right/y down."""
import math

W, H = 210.0, 297.0
CENTER = (W / 2, H / 2)
TARGETS = {"A": (22.0, 25.0), "B": (188.0, 25.0),
           "C": (188.0, 272.0), "D": (22.0, 272.0)}
CW, CH, PITCH_X, PITCH_Y = 62.0, 84.0, 65.0, 87.0
GRID_X = (W - (CW + 2 * PITCH_X)) / 2
GRID_Y = (H - (CH + 2 * PITCH_Y)) / 2


def reflect(p, edge):
    x, y = p
    if edge == "long":
        return W - x, y
    if edge == "short":
        return x, H - y
    raise ValueError("flip must be long or short")


def slot_origin(slot):
    return GRID_X + (slot % 3) * PITCH_X, GRID_Y + (slot // 3) * PITCH_Y


def back_slot(slot, edge):
    row, col = divmod(slot, 3)
    return row * 3 + 2 - col if edge == "long" else (2 - row) * 3 + col


def rigid(p, dx, dy, angle, inverse=False):
    x, y = p[0] - CENTER[0], p[1] - CENTER[1]
    if inverse:
        x, y = x - dx, y - dy
        angle = -angle
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return (CENTER[0] + c*x - s*y + (0 if inverse else dx),
            CENTER[1] + s*x + c*y + (0 if inverse else dy))


def compensate(p, edge, transform):
    return reflect(rigid(reflect(p, edge), *transform, inverse=True), edge)


def fit(offsets):
    if set(offsets) != set(TARGETS):
        raise ValueError("provide each target A, B, C and D once")
    points = []
    for label, (x, y) in TARGETS.items():
        offset = offsets[label]
        if not isinstance(offset, (list, tuple)) or len(offset) != 2 or any(
                type(v) not in (int, float) or not math.isfinite(v) for v in offset):
            raise ValueError(f"target {label} needs a finite [dx,dy] in mm")
        points.append((x + offset[0], y + offset[1]))
    dx = sum(x for x, _ in points)/4 - CENTER[0]
    dy = sum(y for _, y in points)/4 - CENTER[1]
    dot = cross = 0
    for (x, y), (u, v) in zip(TARGETS.values(), points):
        x, y = x-CENTER[0], y-CENTER[1]
        u, v = u-CENTER[0]-dx, v-CENTER[1]-dy
        dot += x*u + y*v
        cross += x*v - y*u
    if math.hypot(dot, cross) < 1e-8:
        raise ValueError("target geometry cannot identify a rotation")
    angle = math.degrees(math.atan2(cross, dot))
    transform = (dx, dy, angle)
    residuals = {}
    for (label, p), (u, v) in zip(TARGETS.items(), points):
        x, y = rigid(p, *transform)
        residuals[label] = [u-x, v-y]
    return transform, residuals
