"""Compare a closed-form small-angle ray with the exact stationarity solve."""

import argparse
import csv
from dataclasses import asdict, astuple, dataclass
from itertools import product
import json
import math
from pathlib import Path
import statistics

from refracted import Scenario, trace


@dataclass(frozen=True)
class Comparison:
    quadratic_crossing_m: float
    quadratic_seconds: float
    quadratic_route_seconds: float
    exact_seconds: float
    predicted_max_tangent: float
    relative_route_error: float
    relative_quadratic_time_error: float
    relative_exact_time_regret: float


def _leg_increments(run, depth, speed):
    """Return exact and quadratic time above the normal-incidence leg."""
    leg = math.hypot(run, depth)
    exact = run * (run / leg) / (speed * (1 + depth / leg))
    quadratic = 0.5 * run * (run / depth) / speed
    return exact, quadratic


def compare(scenario: Scenario) -> Comparison:
    a, b, offset, v1, v2 = astuple(scenario)
    exact = trace(scenario)
    first_weight, second_weight = a * v1, b * v2
    weight_sum = first_weight + second_weight
    gap = abs(offset)
    first_run = gap * (first_weight / weight_sum)
    second_run = gap * (second_weight / weight_sum)
    first_exact, first_quad = _leg_increments(first_run, a, v1)
    second_exact, second_quad = _leg_increments(second_run, b, v2)
    first_best, _ = _leg_increments(exact.source_run_m, a, v1)
    second_best, _ = _leg_increments(exact.receiver_run_m, b, v2)
    normal_time = a / v1 + b / v2
    crossing = math.copysign(first_run, offset)

    return Comparison(
        quadratic_crossing_m=crossing,
        quadratic_seconds=math.fsum((normal_time, first_quad, second_quad)),
        quadratic_route_seconds=math.fsum((normal_time, first_exact, second_exact)),
        exact_seconds=exact.best_seconds,
        predicted_max_tangent=max(first_run / a, second_run / b),
        relative_route_error=abs(exact.crossing_m - crossing) / gap if gap else 0.0,
        relative_quadratic_time_error=math.fsum((
            first_quad, second_quad, -first_best, -second_best
        )) / exact.best_seconds,
        relative_exact_time_regret=math.fsum((
            first_exact, second_exact, -first_best, -second_best
        )) / exact.best_seconds,
    )


def run_study(output: Path):
    rows = []
    for ratio, fraction, normalized_offset, fast_at_source in product(
        (1, 2, 4, 8), (0.1, 0.5, 0.9), (0, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 4), (False, True)
    ):
        if ratio == 1 and fast_at_source:
            continue
        speeds = (1500 * ratio, 1500) if fast_at_source else (1500, 1500 * ratio)
        depth = 1000 * fraction
        scenario = Scenario(depth, 1000 - depth, 1000 * normalized_offset, *speeds)
        rows.append({**asdict(scenario), **asdict(compare(scenario))})
    tangent_limit = 0.2
    near = [row for row in rows if row["predicted_max_tangent"] <= tangent_limit]
    far = [row for row in rows if row["predicted_max_tangent"] > tangent_limit]

    def characterize(group):
        return {
            "rows": len(group),
            "max_crossing_error_over_offset": max(row["relative_route_error"] for row in group),
            "median_relative_quadratic_time_error": statistics.median(
                row["relative_quadratic_time_error"] for row in group
            ),
            "max_relative_quadratic_time_error": max(
                row["relative_quadratic_time_error"] for row in group
            ),
            "max_relative_exact_time_regret": max(row["relative_exact_time_regret"] for row in group),
        }

    summary = {
        "predicted_max_tangent_cutoff": tangent_limit,
        "at_or_below_cutoff": characterize(near),
        "above_cutoff": characterize(far),
    }
    output.mkdir(parents=True, exist_ok=True)
    with (output / "paraxial.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = json.dumps(summary, indent=2, allow_nan=False)
    (output / "paraxial-summary.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    run_study(parser.parse_args().output_dir)
