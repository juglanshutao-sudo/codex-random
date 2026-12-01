#!/usr/bin/env python3
"""Glaze Balance — dry-batch contributions and unity molecular formula."""
import argparse
import hashlib
import json
import math
import sys
from decimal import Decimal
from pathlib import Path

# g/mol; oxide formula units. Provenance and rounding in README.
MASS = {
    "Li2O": 29.879, "Na2O": 61.979, "K2O": 94.196, "MgO": 40.304,
    "CaO": 56.077, "SrO": 103.619, "BaO": 153.326, "ZnO": 81.379,
    "Al2O3": 101.961, "B2O3": 69.617, "SiO2": 60.084, "TiO2": 79.865,
    "Fe2O3": 159.687, "FeO": 71.844, "P2O5": 141.943, "ZrO2": 123.222,
    "MnO": 70.937, "CuO": 79.545, "CoO": 74.932, "SnO2": 150.708,
}
DEFAULT_FLUX = tuple(list(MASS)[:8])


class InputError(ValueError):
    pass


def mapping(value, label):
    if not isinstance(value, dict) or not value:
        raise InputError(f"{label}: expected a nonempty object")
    return value


def fields(obj, required, label):
    mapping(obj, label)
    if set(obj) != set(required):
        raise InputError(f"{label}: expected fields {', '.join(required)}")


def number(value, label, cap):
    if type(value) not in (float, int) or not 0 <= value <= cap or not math.isfinite(value):
        raise InputError(f"{label}: expected a finite number between 0 and {cap}")
    # Avoid numerical underflow in g, mol and normalization for unrealistic inputs.
    if value and value < 1e-12:
        raise InputError(f"{label}: smallest supported positive value is 1e-12")
    return value


def text_field(value, label):
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{label}: expected nonempty text")
    return value


def flux_group(value):
    if not value or any(o not in MASS for o in value) or len(value) != len(set(value)):
        raise InputError("--flux: expected distinct supported oxide symbols separated by commas")
    return sorted(value)


def analysis(material, label):
    fields(material, ("source", "basis", "loi_pct", "oxides_pct"), label)
    text_field(material["source"], f"{label}.source")
    basis = material["basis"]
    if basis not in ("dry", "ignited"):
        raise InputError(f"{label}.basis: expected dry or ignited")
    loi = number(material["loi_pct"], f"{label}.loi_pct", 100)
    oxides = mapping(material["oxides_pct"], f"{label}.oxides_pct")
    for oxide, percent in oxides.items():
        if oxide not in MASS:
            raise InputError(f"{label}: unsupported oxide {oxide}")
        number(percent, f"{label}.{oxide}", 100)
    # Preserve declared decimal assay precision at the inclusive limits.
    total = sum(Decimal(str(pct)) for pct in oxides.values())
    if basis == "dry":
        total += Decimal(str(loi))
    if not 98 <= total <= 102:
        raise InputError(f"{label}: analysis closes at {total:.5g}% on {basis} basis "
                         "(accepted range 98–102%); check units or missing oxides")
    return loi, (1 - loi / 100 if basis == "ignited" else 1), float(total)


def calculate(book, name, flux):
    materials = mapping(book["materials"], "materials")
    recipes = mapping(book["recipes_g"], "recipes_g")
    if name not in recipes:
        raise InputError(f"unknown recipe {name!r}; available: {', '.join(recipes)}")
    recipe = mapping(recipes[name], name)
    lots, masses = {}, {}
    for key, raw in recipe.items():
        if key not in materials:
            raise InputError(f"{name}: unknown material {key!r}")
        grams = number(raw, f"{name}.{key} grams", 1e12)
        if grams == 0:
            raise InputError(f"{name}.{key}: omit zero-gram ingredients")
        item = materials[key]
        loi, retained, closure = analysis(item, key)
        parts = {}
        for oxide, pct in item["oxides_pct"].items():
            g = grams * retained * pct / 100
            parts[oxide] = {"g": g, "mol": g / MASS[oxide]}
            masses.setdefault(oxide, []).append(g)
        known = math.fsum(x["g"] for x in parts.values())
        loss = grams * loi / 100
        lots[key] = {"input_g": grams, "source": item["source"], "basis": item["basis"],
                     "closure_basis_pct": closure, "loi_g": loss, "oxide_g": known,
                     "residual_g": grams - known - loss, "contributions": parts}
    oxide_g = {o: math.fsum(gs) for o, gs in masses.items()}
    moles = {o: g / MASS[o] for o, g in oxide_g.items()}
    denominator = math.fsum(moles.get(o, 0) for o in flux)
    if denominator <= 0:
        raise InputError(f"{name}: zero moles in selected flux group ({', '.join(flux)})")
    known_g = math.fsum(oxide_g.values())
    for lot in lots.values():
        for rec in lot["contributions"].values():
            rec["umf"] = rec["mol"] / denominator
    totals = {o: {"g": oxide_g[o], "g_per_mol": MASS[o], "mol": moles[o],
                  "umf": moles[o] / denominator, "known_oxide_wt_pct": 100 * oxide_g[o] / known_g}
              for o in sorted(moles)}
    return {"recipe": name, "flux_oxides": flux, "flux_mol": denominator,
            "batch_g": math.fsum(recipe.values()), "oxide_g": known_g,
            "loi_g": math.fsum(lot["loi_g"] for lot in lots.values()),
            "residual_g": math.fsum(lot["residual_g"] for lot in lots.values()),
            "oxides": totals, "materials": lots}


def difference(a, b):
    oxides = sorted(a["oxides"].keys() | b["oxides"].keys())
    # Compare equal dry masses. Doubling a batch changes neither cause.
    inverse_flux_a = a["batch_g"] / a["flux_mol"]
    inverse_flux_b = b["batch_g"] / b["flux_mol"]
    delta = {}
    for o in oxides:
        left, right = (r["oxides"].get(o, {}) for r in (a, b))
        contributors = {}
        for k in sorted(a["materials"].keys() | b["materials"].keys()):
            before, after = (r["materials"].get(k, {}).get("contributions", {}).get(o, {})
                             for r in (a, b))
            d = after.get("umf", 0) - before.get("umf", 0)
            if d:
                contributors[k] = d
        per_gram_a = left.get("mol", 0) / a["batch_g"]
        per_gram_b = right.get("mol", 0) / b["batch_g"]
        # Symmetric product difference: Δ(xy) = mean(y)Δx + mean(x)Δy.
        composition = (per_gram_b - per_gram_a) * (inverse_flux_a + inverse_flux_b) / 2
        normalization = (inverse_flux_b - inverse_flux_a) * (per_gram_a + per_gram_b) / 2
        delta[o] = {"oxide_composition_effect_umf": composition,
                    "flux_normalization_effect_umf": normalization,
                    "delta_g": right.get("g", 0) - left.get("g", 0),
                    "delta_umf": right.get("umf", 0) - left.get("umf", 0),
                    "material_delta_umf": contributors}
    return delta


def report(data, trace=False):
    for r in data["results"]:
        print(f"\n{r['recipe']}    {r['batch_g']:g} g dry batch")
        print(f"Oxides {r['oxide_g']:.4f} g   LOI {r['loi_g']:.4f} g   "
              f"Closure residual {r['residual_g']:+.4f} g")
        print(f"Unity denominator {r['flux_mol']:.7g} mol  [{', '.join(r['flux_oxides'])}]")
        print("Oxide        grams        mol        UMF   oxide wt%")
        for o, row in r["oxides"].items():
            print(f"{o:<8} {row['g']:9.4f} {row['mol']:10.5f} {row['umf']:10.5f}"
                  f" {row['known_oxide_wt_pct']:10.3f}")
        if trace:
            for k, lot in r["materials"].items():
                print(f"  {k} · {lot['input_g']:g} g · {lot['source']}")
                print("    " + "  ".join(f"{o} {c['g']:.4f} g / {c['umf']:.5f} UMF"
                                         for o, c in lot["contributions"].items()))
    if "difference" in data:
        print("\nB minus A              grams         UMF")
        for o, d in data["difference"].items():
            print(f"{o:<17} {d['delta_g']:+10.4f} {d['delta_umf']:+11.5f}")
            if trace:
                print(f"  Per equal dry mass: oxide {d['oxide_composition_effect_umf']:+.5f} UMF,"
                      f" flux denominator {d['flux_normalization_effect_umf']:+.5f} UMF")
                print("  " + "  ".join(f"{k} {v:+.5f}" for k, v in d["material_delta_umf"].items()))


def unique_object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise InputError(f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbook", type=Path, help="UTF-8 JSON with materials and recipes_g")
    p.add_argument("recipe", help="first recipe ID")
    p.add_argument("compare", nargs="?", help="second recipe ID (B minus A)")
    p.add_argument("--flux", help="unity denominator oxides, e.g. Na2O,K2O,CaO")
    p.add_argument("--json", action="store_true", help="full machine-readable ledger")
    p.add_argument("--trace", action="store_true", help="show per-material contributions")
    args = p.parse_args(argv)
    try:
        raw = args.workbook.read_bytes()
        book = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
        fields(book, ("materials", "recipes_g"), "workbook")
        flux = flux_group(DEFAULT_FLUX if args.flux is None else
                          [s.strip() for s in args.flux.split(",")])
        a = calculate(book, args.recipe, flux)
        data = {"schema": "glaze-balance/1", "source_sha256": hashlib.sha256(raw).hexdigest(),
                "results": [a]}
        if args.compare is not None:
            b = calculate(book, args.compare, flux)
            data["results"].append(b)
            data["difference"] = difference(a, b)
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))
        else:
            report(data, trace=args.trace)
    except (ValueError, OSError, RecursionError) as e:
        p.exit(2, f"glaze: {e}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
