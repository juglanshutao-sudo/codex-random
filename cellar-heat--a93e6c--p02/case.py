"""Query one wall and compare all three models against the same forcing."""
import argparse
import math

from conduction import Wall, errors, exact, finite_volume, frequency, lag_hours, one_capacity


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    for name, default, unit in [
        ("thickness", 0.18, "wall thickness, m"), ("period", 24., "outside cycle, hours"),
        ("conductivity", 0.72, "conductivity, W/(m K)"), ("capacity", 1512000., "volumetric heat capacity, J/(m³ K)"),
        ("ro", 0.04, "outside film resistance, m² K/W"), ("ri", 0.13, "inside film resistance, m² K/W"),
        ("amplitude", 1., "outdoor temperature amplitude, K"),
    ]:
        p.add_argument("--" + name, type=float, default=default, help=unit)
    p.add_argument("--cells", type=int, default=64, help="number of grid cells")
    args = p.parse_args()
    try:
        w = Wall(args.thickness, args.conductivity, args.capacity, args.ro, args.ri)
        om = frequency(args.period)
        if not math.isfinite(args.amplitude) or args.amplitude <= 0:
            raise ValueError("Amplitude must be finite and positive.")
        ref = exact(w, om)
        mesh = finite_volume(w, om, args.cells)
        methods = [("continuum", ref), ("2R1C", one_capacity(w, om)), (f"FV({args.cells})", mesh.indoor_flux)]
        print("Indoor heat flux under a sinusoidal outdoor load; indoor air held constant.")
        print(f"Thickness {w.thickness:g} m | Period {args.period:g} h | U {w.steady_gain:.5g} W/(m² K)")
        print("method        peak W/m²     gain/U      lag h   amplitude err %   lag err h")
        for name, gain in methods:
            e = errors(gain, ref, args.period)
            print(f"{name:12} {args.amplitude * abs(gain):10.5g} {abs(gain) / w.steady_gain:10.5f} "
                  f"{lag_hours(gain, args.period):10.4f} {e['amplitude_error_pct']:17.3f} {e['lag_error_h']:11.4f}")
        print(f"FV storage balance residual {mesh.balance_residual:.2e}; lag refers to a single cycle.")
    except (ValueError, ArithmeticError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
