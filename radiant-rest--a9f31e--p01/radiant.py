"""Time to a prescribed temperature for a lumped body cooling by radiation."""
import argparse
import json
import math
from dataclasses import asdict, dataclass

from scipy.integrate import quad

SIGMA = 5.670374419e-8  # W m^-2 K^-4 (CODATA)


def conductance(excess):
    """Return h/(epsilon*sigma*Ta**3), where excess=(T-Ta)/Ta."""
    return (2 + excess) * (1 + (1 + excess) ** 2)


def dimensionless(excess, log_drop):
    """Times in units C/(epsilon*sigma*A*Ta**3), for a log excess drop."""
    # Average over a unit-length domain even for a target very close to Ti.
    def inverse_h(s):
        return 1 / conductance(excess * math.exp(-s * log_drop))

    mean_resistance = quad(inverse_h, 0.0, 1.0, epsabs=0, epsrel=5e-13)[0]
    return {
        "nonlinear": log_drop * mean_resistance,
        "ambient": log_drop / 4,
        "initial": log_drop / conductance(excess),
    }


@dataclass(frozen=True)
class Body:
    ambient_K: float
    initial_K: float
    target_K: float
    capacity_J_K: float
    area_m2: float
    emissivity: float

    def solve(self, include_midpoint=False):
        if any(not math.isfinite(value) or value <= 0 for value in asdict(self).values()):
            raise ValueError("Temperatures (K), capacity (J/K), area (m²) and emissivity must be finite and positive.")
        if self.emissivity > 1:
            raise ValueError("Emissivity must be at most 1.")
        if not self.ambient_K < self.target_K < self.initial_K:
            raise ValueError("Cooling requires ambient < target < initial in K. Reaching ambient takes infinite time.")
        start = self.initial_K - self.ambient_K
        end = self.target_K - self.ambient_K
        log_drop = math.log1p((self.initial_K - self.target_K) / end)
        try:
            unit = self.capacity_J_K / (self.emissivity * self.area_m2 * SIGMA * self.ambient_K**3)
            tau = dimensionless(start / self.ambient_K, log_drop)
            if include_midpoint:
                tau["log_midpoint"] = midpoint_time(start / self.ambient_K, log_drop)
            times = {method: unit * time for method, time in tau.items()}
            if not all(math.isfinite(t) and t > 0 for t in times.values()):
                raise ValueError("Case exceeds floating-point range.")
        except (OverflowError, ZeroDivisionError) as exc:
            raise ValueError("Case exceeds floating-point range.") from exc
        return {"inputs": asdict(self), "time_s": times, "error_pct": errors(tau)}


def midpoint_time(excess, log_drop):
    """Midpoint rule in log excess; one fixed coefficient per target."""
    return log_drop / conductance(excess * math.exp(-0.5 * log_drop))


def errors(times):
    reference = times["nonlinear"]
    return {method: 100 * (t / reference - 1) for method, t in times.items() if method != "nonlinear"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    case = commands.add_parser("case", help="Predict time to target; print JSON with SI units.")
    for name, help_text in [
        ("ambient", "Isothermal enclosure temperature in K"),
        ("initial", "Starting body temperature in K"),
        ("target", "Desired body temperature in K"),
        ("capacity", "Total body heat capacity in J/K"),
        ("area", "Radiating area in square meters"),
        ("emissivity", "Gray surface emissivity (0, 1]"),
    ]:
        case.add_argument("--" + name, type=float, required=True, help=help_text)
    study = commands.add_parser("study", help="Reproduce the predefined sweep, CSVs and figure.")
    study.add_argument("--out", required=True, help="Output directory")
    verify = commands.add_parser("verify", help="Check errors.csv against an independent closed form.")
    verify.add_argument("--results", required=True, help="Directory produced by study")
    args = parser.parse_args()
    try:
        if args.command == "case":
            result = Body(args.ambient, args.initial, args.target, args.capacity, args.area, args.emissivity).solve(include_midpoint=True)
            print(json.dumps(result, indent=2, allow_nan=False))
        elif args.command == "verify":
            from verify_grid import verify
            print(json.dumps(verify(args.results), indent=2))
        else:
            from experiment import generate
            generate(args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
