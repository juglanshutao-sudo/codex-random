"""Travel times for transmission across one planar boundary."""

import argparse
from dataclasses import asdict, astuple, dataclass
from decimal import Decimal, localcontext
import json
import math


@dataclass(frozen=True)
class Scenario:
    source_depth_m: float
    receiver_depth_m: float
    offset_m: float
    source_speed_mps: float
    receiver_speed_mps: float

    def __post_init__(self):
        for name in (
            "source_depth_m", "receiver_depth_m", "source_speed_mps", "receiver_speed_mps"
        ):
            value = getattr(self, name)
            if not 1e-9 <= value <= 1e9:
                raise ValueError(f"{name} must be in [1e-9, 1e9]")
        if not math.isfinite(self.offset_m) or abs(self.offset_m) > 1e9:
            raise ValueError("offset_m must be finite and within ±1e9")


@dataclass(frozen=True)
class Result:
    crossing_m: float
    source_run_m: float
    receiver_run_m: float
    best_seconds: float
    straight_crossing_m: float
    straight_seconds: float
    straight_penalty_percent: float
    source_angle_deg: float
    receiver_angle_deg: float
    normalized_snell_residual: float


@dataclass(frozen=True)
class Audit:
    reference_crossing_m: str
    reference_seconds: str
    scaled_crossing_error: float
    relative_time_error: float
    within_tolerance: bool


TOLERANCE = 2e-12


def _normalized_derivative(first_run, second_run, first_depth, second_depth, first_speed, second_speed):
    slow = min(first_speed, second_speed)
    first_scale, second_scale = slow / first_speed, slow / second_speed
    first_leg = math.hypot(first_run, first_depth)
    second_leg = math.hypot(second_run, second_depth)
    first_sine, second_sine = first_run / first_leg, second_run / second_leg

    if first_run >= first_depth and second_run >= second_depth:
        # 1 - sin(angle) = cos(angle)**2 / (1 + sin(angle)).
        # Preserve both small deficits even when sin(angle) rounds to 1.
        first_deficit = (first_depth / first_leg) ** 2 / (1 + first_sine)
        second_deficit = (second_depth / second_leg) ** 2 / (1 + second_sine)
        scale_difference = (second_speed - first_speed) / max(first_speed, second_speed)
        return math.fsum((
            scale_difference, -first_scale * first_deficit, second_scale * second_deficit
        ))
    return first_scale * first_sine - second_scale * second_sine


def _horizontal_runs(gap, first_depth, second_depth, first_speed, second_speed):
    """Bisect on the shorter horizontal run to avoid cancellation near an endpoint."""
    half = gap / 2
    if _normalized_derivative(half, half, first_depth, second_depth, first_speed, second_speed) < 0:
        second_run, first_run = _horizontal_runs(
            gap, second_depth, first_depth, second_speed, first_speed
        )
        return first_run, second_run
    lo, hi = 0.0, half
    for _ in range(256):
        mid = lo + (hi - lo) / 2
        if mid in (lo, hi):
            break
        residual = _normalized_derivative(
            mid, gap - mid, first_depth, second_depth, first_speed, second_speed
        )
        if residual == 0:
            return mid, gap - mid
        if residual < 0:
            lo = mid
        else:
            hi = mid
    nearest = min(
        (lo, hi),
        key=lambda x: abs(_normalized_derivative(
            x, gap - x, first_depth, second_depth, first_speed, second_speed
        )),
    )
    return nearest, gap - nearest


def trace(scenario: Scenario) -> Result:
    """Return the earliest transmitted ray and the corresponding straight baseline."""
    a, b, offset, first_speed, second_speed = astuple(scenario)
    gap = abs(offset)
    depth_sum = a + b
    straight_first, straight_second = gap * (a / depth_sum), gap * (b / depth_sum)
    straight = math.hypot(straight_first, a) / first_speed + math.hypot(straight_second, b) / second_speed

    if gap == 0 or first_speed == second_speed:
        first_run, second_run = straight_first, straight_second
    else:
        first_run, second_run = _horizontal_runs(gap, a, b, first_speed, second_speed)
    best = math.hypot(first_run, a) / first_speed + math.hypot(second_run, b) / second_speed
    residual = _normalized_derivative(first_run, second_run, a, b, first_speed, second_speed)

    penalty_seconds = straight - best
    # Two independently evaluated sums of rounded positive leg times can
    # reverse order within a few ulps. Keep larger reversals observable.
    if -8 * math.ulp(max(straight, best)) <= penalty_seconds < 0:
        penalty_seconds = 0.0
    return Result(
        crossing_m=math.copysign(first_run, offset),
        source_run_m=first_run,
        receiver_run_m=second_run,
        best_seconds=best,
        straight_crossing_m=math.copysign(straight_first, offset),
        straight_seconds=straight,
        straight_penalty_percent=100 * penalty_seconds / best,
        source_angle_deg=math.degrees(math.atan2(first_run, a)),
        receiver_angle_deg=math.degrees(math.atan2(second_run, b)),
        normalized_snell_residual=abs(residual),
    )


def audit(scenario: Scenario, result: Result) -> Audit:
    """Compare with a direct minimization of the time objective in decimal arithmetic."""
    with localcontext() as context:
        context.prec = 70
        a, b, offset, first_speed, second_speed = map(
            Decimal.from_float, astuple(scenario)
        )
        gap = abs(offset)

        def objective(x):
            return (a * a + x * x).sqrt() / first_speed + (
                b * b + (gap - x) ** 2
            ).sqrt() / second_speed

        low, high = Decimal(0), gap
        if gap:
            for _ in range(220):
                third = (high - low) / 3
                left, right = low + third, high - third
                if objective(left) <= objective(right):
                    high = right
                else:
                    low = left
        x = (low + high) / 2
        signed_crossing = x.copy_sign(offset)
        exact_time = objective(x)
        crossing_error = float(abs(Decimal.from_float(result.crossing_m) - signed_crossing) / max(1, gap))
        time_error = float(abs(Decimal.from_float(result.best_seconds) - exact_time) / exact_time)
        return Audit(
            reference_crossing_m=format(signed_crossing, ".32g"),
            reference_seconds=format(exact_time, ".32g"),
            scaled_crossing_error=crossing_error,
            relative_time_error=time_error,
            within_tolerance=max(crossing_error, time_error, result.normalized_snell_residual) <= TOLERANCE,
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Trace a single ray through two uniform layers.")
    parser.add_argument("--source-depth-m", type=float, required=True)
    parser.add_argument("--receiver-depth-m", type=float, required=True)
    parser.add_argument("--offset-m", type=float, required=True)
    parser.add_argument("--source-speed-mps", type=float, required=True)
    parser.add_argument("--receiver-speed-mps", type=float, required=True)
    parser.add_argument("--audit", action="store_true", help="Compare with a high-precision objective search.")
    arguments = vars(parser.parse_args(argv))
    calculate_audit = arguments.pop("audit")
    try:
        scenario = Scenario(**arguments)
    except ValueError as error:
        parser.error(str(error))
    result = trace(scenario)
    payload = {"scenario": arguments, "result": asdict(result)}
    if calculate_audit:
        comparison = audit(scenario, result)
        payload["audit"] = asdict(comparison)
    print(json.dumps(payload, indent=2, allow_nan=False))
    return int(calculate_audit and not comparison.within_tolerance)


if __name__ == "__main__":
    raise SystemExit(main())
