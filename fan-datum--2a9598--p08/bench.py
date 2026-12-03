"""Job-bound paper measurements for full-size printed templates."""
import csv
from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json

COLUMNS = ("plan_id", "checkpoint", "target_mm", "measured_mm", "place")


def plan_code(spec):
    # A layout edition distinguishes templates with different registration systems.
    values = asdict(spec)
    for key in ("treble", "bass", "nut_spread", "bridge_spread", "nut_margin", "end_extra"):
        values[key] = float(values[key])
    return sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:8].upper() + "-P3"


def checkpoints(board, sheets):
    for i in range(1, sheets + 1):
        for axis in ("X","Y"):
            yield f"P{i}-{axis}", 100, f"Page {i} / {axis} ruler / end tick centres"
    for i in range(1, sheets):
        for side in ("L","R"):
            yield f"J{i}-{side}", 50, f"Join {i} / {side} margin / A to B tick centres"
    spec = board.spec
    frets = sorted({min(12,spec.frets), min(24,spec.frets)})
    for string in (1,spec.strings):
        scale = board.scale(board.string_parameter(string))
        for k in frets:
            yield f"S{string}-F{k}", scale*(1-2**(-k/12)), f"Along S{string} / nut face to fret {k} centre"
        yield f"S{string}-B", scale, f"Along S{string} / nut face to theoretical saddle"


def write_sheet(path, board, sheets):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        for key, target, place in checkpoints(board, sheets):
            writer.writerow((plan_code(board.spec), key, f"{target:.6f}", "", place))


def positive(text, name):
    try:
        value = Decimal(str(text))
    except InvalidOperation as error:
        raise ValueError(f"{name} must be a finite positive measurement in mm") from error
    if not value.is_finite() or not 0 < value <= 10000:
        raise ValueError(f"{name} must be a finite positive measurement up to 10000 mm")
    return value


def check_sheet(path, board, sheets, tolerance):
    tolerance = positive(tolerance, "tolerance")
    targets = {key: Decimal(f"{target:.6f}") for key, target, _ in checkpoints(board, sheets)}
    expected_plan = plan_code(board.spec)
    seen, missing, failed = set(), [], []
    axis_errors = {}
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or len(reader.fieldnames) != len(COLUMNS) or set(reader.fieldnames) != set(COLUMNS):
            raise ValueError("unexpected checklist column names; use the generated bench-check.csv")
        for row in reader:
            key = row["checkpoint"]
            if None in row or any(v is None for v in row.values()):
                raise ValueError("incomplete or extra CSV cells")
            if row["plan_id"] != expected_plan:
                raise ValueError(f"wrong plan or layout edition; expected {expected_plan}")
            if key not in targets or key in seen:
                raise ValueError(f"unknown or repeated checkpoint: {key}")
            wanted = targets[key]
            if positive(row["target_mm"], f"{key} target") != wanted:
                raise ValueError(f"target was changed at {key}; restore it from the generated sheet")
            seen.add(key)
            if not row["measured_mm"].strip():
                missing.append(key)
                continue
            delta = positive(row["measured_mm"],key)-wanted
            if key.startswith("P"):
                page, axis = key.split("-")
                axis_errors.setdefault(page,{})[axis] = delta
            if abs(delta) > tolerance:
                failed.append({"checkpoint":key, "measured_mm":row["measured_mm"], "error_mm":float(delta)})
    if seen != set(targets):
        raise ValueError("missing checkpoint rows: " + ", ".join(sorted(set(targets)-seen)))

    notes = []
    for page, err in axis_errors.items():
        if set(err) != {"X","Y"} or max(abs(v) for v in err.values()) <= tolerance:
            continue
        if abs(err["X"]-err["Y"]) > tolerance:
            notes.append(f"{page}: X and Y differ. Check driver settings and measure both axes on a fresh print.")
        else:
            notes.append(f"{page}: inspect paper size and scaling. Print again at Actual Size and remeasure both bars.")
    if any(row["checkpoint"].startswith("J") for row in failed):
        notes.append("Re-align both crosses of the indicated join. Measure the A-to-B span on both margins again.")
    if any(row["checkpoint"].startswith("S") for row in failed):
        notes.append("Recheck page rulers, joins, string number and the starting point at the nut. Repeat the affected span.")
    state = "outside_tolerance" if failed else "incomplete" if missing else "within_tolerance"
    return dict(plan_id=expected_plan, status=state, tolerance_mm=float(tolerance), required=len(targets),
                measured=len(targets)-len(missing), missing=missing, failed=failed, guidance=notes)
