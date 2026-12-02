"""Independent direct Fresnel integral. Coordinate u=r²/(lambda_design*f)."""
import argparse
import cmath
import json
import math


def field(mask, design_nm, probe_nm, focal_mm, z_mm, steps):
    if not mask or any(bit not in "01" for bit in mask):
        raise ValueError("expected a nonempty binary ring mask")
    if min(design_nm, probe_nm, focal_mm, z_mm, steps) <= 0:
        raise ValueError("wavelengths, distances and subdivisions must be positive")
    phase_step = math.pi * (design_nm / probe_nm) * (focal_mm / z_mm)
    # Includes the 1/i prefactor. The common exp(ikz) carrier is removed.
    terms = [cmath.exp(1j * phase_step * (zone + (j + 0.5) / steps))
             for zone, bit in enumerate(mask) if bit == "1"
             for j in range(steps)]
    return -1j * phase_step / steps * complex(
        math.fsum(v.real for v in terms), math.fsum(v.imag for v in terms))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask", default="10" * 8)
    parser.add_argument("--design-nm", type=float, default=532)
    parser.add_argument("--probe-nm", type=float, default=532)
    parser.add_argument("--focal-mm", type=float, default=100)
    parser.add_argument("--z-mm", type=float, default=100)
    parser.add_argument("--steps", type=int, default=4096)
    args = parser.parse_args()
    a = field(args.mask, args.design_nm, args.probe_nm, args.focal_mm, args.z_mm, args.steps)
    print(json.dumps({"real": a.real, "imag": a.imag, "irradiance_ratio": abs(a)**2}))
