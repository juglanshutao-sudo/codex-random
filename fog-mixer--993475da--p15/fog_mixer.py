#!/usr/bin/env python3
"""Adiabatic, isobaric mixing of gas-only inlets with liquid at outlet equilibrium."""
import argparse
import json
import math
from pathlib import Path
import sys

EPSILON = 0.621945                      # molar mass ratio water / dry air
CP_DRY, CP_VAPOR, CP_LIQUID = 1.006, 1.86, 4.186  # kJ/(kg K)
H_VAPOR_0 = 2501.0                     # kJ/kg, liquid reference at 0 °C


def saturation_kpa(t):
    """IAPWS-IF97 region 4, eq. (30), pure liquid-water saturation pressure."""
    kelvin = t + 273.15
    theta = kelvin - 0.23855557567849 / (kelvin - 650.17534844798)
    a = theta**2 + 1167.0521452767 * theta - 724213.16703206
    b = -17.073846940092 * theta**2 + 12020.82470247 * theta - 3232555.0322333
    c = 14.915108613530 * theta**2 - 4823.2657361591 * theta + 405113.40542057
    return 1000 * (2 * c / (-b + math.sqrt(b*b - 4*a*c)))**4


def ratio(t, rh_fraction, pressure):
    pv = rh_fraction * saturation_kpa(t)
    return EPSILON * pv / (pressure - pv)


def gas_enthalpy(t, vapor):
    return CP_DRY * t + vapor * (H_VAPOR_0 + CP_VAPOR * t)


def humidity_from_bulbs(dry, wet, pressure):
    """Gas humidity from adiabatic saturation with supply liquid at wet °C."""
    latent = H_VAPOR_0 + (CP_VAPOR - CP_LIQUID)*wet
    return (latent*ratio(wet, 1, pressure) - CP_DRY*(dry-wet)) / (
        H_VAPOR_0 + CP_VAPOR*dry - CP_LIQUID*wet)


def liquid_wet_bulb(dry, vapor, pressure):
    """Invert the adiabatic-saturator balance on the liquid range [0, dry]."""
    low, high = 0.0, dry
    minimum = humidity_from_bulbs(dry, low, pressure)
    if vapor < minimum - 1e-15:
        return None
    if vapor <= minimum:
        return 0.0
    for _ in range(60):
        middle = (low + high) / 2
        if middle in (low, high):
            break
        if humidity_from_bulbs(dry, middle, pressure) < vapor:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def finite_sum(terms):
    try:
        value = math.fsum(terms)
    except OverflowError:
        raise ValueError("flow total exceeds the numeric range") from None
    if not math.isfinite(value):
        raise ValueError("flow total exceeds the numeric range")
    return value


def check_keys(obj, expected, path):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{path} requires exactly the fields {', '.join(expected)}")


def number(obj, key, path, lo, hi=math.inf):
    value = obj[key]
    try:
        if type(value) in (int, float) and math.isfinite(value) and lo <= value <= hi:
            return float(value)
    except OverflowError:
        pass
    limits = f"[{lo}, {hi}]" if hi != math.inf else f"[{lo}, infinity)"
    raise ValueError(f"{path}.{key} must be a finite number in {limits}")


def mix(case):
    """Solve a case in the documented JSON schema and return unit-labelled SI data."""
    check_keys(case, ("pressure_kpa", "streams"), "case")
    pressure = number(case, "pressure_kpa", "case", 50, 120)
    streams = case["streams"]
    if not isinstance(streams, list) or len(streams) < 2:
        raise ValueError("case.streams must be an array of at least two streams")
    inlets = []
    normalized = []
    for i, stream in enumerate(streams):
        path = f"streams[{i}]"
        if not isinstance(stream, dict):
            raise ValueError(f"{path} must be an object")
        humidity_fields = stream.keys() & {"rh_percent", "wet_bulb_c"}
        flow_fields = stream.keys() & {"dry_flow_kg_s", "volume_flow_m3_s"}
        if len(humidity_fields) != 1 or len(flow_fields) != 1:
            raise ValueError(f"{path} needs exactly one of rh_percent/wet_bulb_c "
                             "and one of dry_flow_kg_s/volume_flow_m3_s")
        humidity_key, = humidity_fields
        flow_key, = flow_fields
        check_keys(stream, ("temperature_c", humidity_key, flow_key), path)
        t = number(stream, "temperature_c", path, 0, 60)
        if humidity_key == "rh_percent":
            rh = number(stream, humidity_key, path, 0, 100)
            w = ratio(t, rh / 100, pressure)
        else:
            wet = number(stream, humidity_key, path, 0, t)
            w = humidity_from_bulbs(t, wet, pressure)
            if w < -1e-15:
                raise ValueError(f"{path}.wet_bulb_c implies negative humidity at this dry bulb and pressure")
            w = max(0.0, w)
        # SI ideal-gas specific volume per kg of dry air. R_da is in kPa m³/(kg K).
        specific_volume = 0.287042*(t + 273.15)*(1 + w/EPSILON)/pressure
        flow = number(stream, flow_key, path, 0)
        m = flow if flow_key == "dry_flow_kg_s" else flow / specific_volume
        inlets.append((m, t, w, gas_enthalpy(t, w)))
        normalized.append({"temperature_c": t, "vapor_kg_kg_da": w,
                           "specific_volume_m3_kg_da": specific_volume, "dry_flow_kg_s": m})
    total = finite_sum(state[0] for state in inlets)
    if total == 0:
        raise ValueError("at least one dry_flow_kg_s must be positive")

    fractions = [(m / total, t, w, h) for m, t, w, h in inlets if m]
    water = math.fsum(f*w for f, t, w, h in fractions)
    energy = math.fsum(f*h for f, t, w, h in fractions)
    # Direct sensible-energy weighting avoids subtracting nearly equal latent terms.
    sensible = math.fsum(f*(CP_DRY + CP_VAPOR*w)*t for f, t, w, h in fractions)
    trial = sensible / (CP_DRY + CP_VAPOR*water)
    trial_rh = 100 * pressure * (water / (EPSILON + water)) / saturation_kpa(trial)
    saturation = ratio(trial, 1, pressure)
    roundoff = 128 * math.ulp(max(saturation, water))
    t, vapor, liquid = trial, water, 0.0
    phase = "saturated" if abs(water - saturation) <= roundoff else "unsaturated"
    if water > saturation + roundoff:
        phase = "fog"
        lo, hi = trial, max(state[1] for state in fractions)
        # Above the dew point all water is vapor. This continuation keeps the
        # bracket physical all the way to the warmest active inlet.
        for _ in range(80):
            mid = (lo + hi) / 2
            if mid in (lo, hi):
                break
            w = min(water, ratio(mid, 1, pressure))
            h = gas_enthalpy(mid, w) + (water - w)*CP_LIQUID*mid
            if h < energy:
                lo = mid
            else:
                hi = mid
        t = (lo + hi) / 2
        vapor = min(water, ratio(t, 1, pressure))
        liquid = water - vapor

    h_gas = gas_enthalpy(t, vapor)
    h_liquid = liquid * CP_LIQUID * t
    water_in = finite_sum(m*w for m, t0, w, h in inlets)
    heat_in = finite_sum(m*h for m, t0, w, h in inlets)
    water_out = finite_sum([total*vapor, total*liquid])
    heat_out = finite_sum([total*h_gas, total*h_liquid])
    wet = t if phase != "unsaturated" else liquid_wet_bulb(t, vapor, pressure)
    return {
        "pressure_kpa": pressure, "total_dry_flow_kg_s": total, "normalized_inlets": normalized,
        "all_vapor_trial": {"temperature_c": trial, "rh_percent": trial_rh},
        "outlet": {"phase": phase, "temperature_c": t, "wet_bulb_c": wet,
                   "wet_bulb_status": "below_liquid_range" if wet is None else "liquid_water",
                   "rh_percent": trial_rh if phase == "unsaturated" else 100.0,
                   "vapor_kg_kg_da": vapor, "liquid_kg_kg_da": liquid,
                   "liquid_kg_s": liquid*total, "gas_enthalpy_kj_kg_da": h_gas,
                   "liquid_enthalpy_kj_kg_da": h_liquid},
        "balance": {"water_in_kg_s": water_in, "water_out_kg_s": water_out,
                    "water_residual_kg_s": water_out - water_in,
                    "enthalpy_in_kw": heat_in, "enthalpy_out_kw": heat_out,
                    "enthalpy_residual_kw": heat_out - heat_in},
    }


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field: {key}")
        obj[key] = value
    return obj


def load_case(filename):
    raw = sys.stdin.read() if filename == "-" else Path(filename).read_text(encoding="utf-8")
    return json.loads(raw, object_pairs_hook=unique_fields)


def report(result):
    o, trial, b = (result[k] for k in ("outlet", "all_vapor_trial", "balance"))
    wet = o["wet_bulb_c"]
    wet_reading = "below 0 °C liquid-water range" if wet is None else f"{wet:.4f} °C"
    notes = []
    if o["phase"] != "saturated" and abs(trial["rh_percent"] - 100) < .01:
        margin = trial["rh_percent"] - 100
        notes.append(f"Near saturation (trial RH minus 100%: {margin:+.3e} percentage points). "
                     "Phase can depend on the saturation-pressure model. See sensitivity.py.")
    return "\n".join([
        f"Pressure {result['pressure_kpa']:g} kPa   |   Dry air {result['total_dry_flow_kg_s']:.6g} kg/s",
        f"All-vapor trial   {trial['temperature_c']:.4f} °C   {trial['rh_percent']:.3f}% RH",
        f"Outlet ({o['phase']})   {o['temperature_c']:.4f} °C   {o['rh_percent']:.3f}% RH",
        f"Thermodynamic wet bulb   {wet_reading}",
        f"Vapor {1000*o['vapor_kg_kg_da']:.5f} g/kg dry air   |   Liquid {1000*o['liquid_kg_kg_da']:.5f} g/kg dry air",
        f"Condensate {o['liquid_kg_s']:.8g} kg/s",
        f"Outlet minus inlet   water {b['water_residual_kg_s']:+.3e} kg/s   enthalpy {b['enthalpy_residual_kw']:+.3e} kW",
    ] + notes)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", help="case JSON file, or '-' for standard input")
    cli.add_argument("--json", action="store_true", help="emit full machine-readable balances")
    args = cli.parse_args()
    try:
        result = mix(load_case(args.case))
    except (OSError, ValueError) as exc:
        cli.exit(2, f"fog-mixer: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False) if args.json else report(result))


if __name__ == "__main__":
    main()
