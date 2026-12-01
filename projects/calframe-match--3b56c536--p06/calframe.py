#!/usr/bin/env python3
"""Audit a FITS imaging session against a library of prebuilt calibration masters."""
import argparse
import json
import os
import sys
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from fits_primary import read_primary
from policy import match_fields, FIELDS, VARIABLE, canonical_number, extract, load_profile

EXTENSIONS = (".fit", ".fits", ".fts")


def scan(roots, role, profile, errors, inventory):
    seen, frames = set(), []
    for root in roots:
        if not root.is_dir():
            raise ValueError(f"input directory is unavailable: {root}")
        def walk_error(exc):
            errors.append({"path": str(exc.filename), "role": role, "reason": str(exc)})
        for folder, dirs, names in os.walk(root, onerror=walk_error):
            dirs.sort()
            for name in sorted(names):
                path = Path(folder) / name
                lower = name.lower()
                if not lower.endswith(EXTENSIONS):
                    if any(lower.endswith(ext + comp) for ext in EXTENSIONS for comp in (".gz", ".fz")):
                        errors.append({"path": str(path), "role": role, "reason": "compressed FITS unsupported"})
                    continue
                try:
                    real = path.resolve(strict=True)
                    if real in seen:
                        continue
                    seen.add(real)
                    if not path.is_file():
                        raise ValueError("expected a regular FITS file")
                    facts = extract(read_primary(path), profile)
                    kind = facts["kind"]["value"]
                    frame = {"path": str(path), "role": role, "kind": kind, "facts": facts}
                    inventory.append(frame)
                    allowed = ("light",) if role == "lights" else FIELDS
                    if kind not in allowed:
                        obs = facts["kind"]
                        raise ValueError(f"unexpected or unknown frame type ({obs['state']}, {obs['observations']})")
                    frames.append(frame)
                except (ValueError, OSError, RuntimeError) as exc:
                    errors.append({"path": str(path), "role": role, "reason": str(exc)})
    return sorted(frames, key=lambda frame: frame["path"])


def compare(light, master, kind, profile):
    reasons, distances = [], {}
    score = Fraction(0)
    for field in match_fields(kind, profile):
        a, b = light["facts"][field], master["facts"][field]
        if a["state"] != "known" or b["state"] != "known":
            reasons.append({"field": field, "test": "unknown", "light": a["state"], "master": b["state"]})
        elif field in VARIABLE:
            delta = abs(Decimal(a["value"]) - Decimal(b["value"]))
            tol = Decimal(profile["tolerances"][field])
            distances[field] = canonical_number(delta)
            if delta > tol:
                reasons.append({"field": field, "test": "mismatch", "light": a["value"], "master": b["value"],
                                "delta": canonical_number(delta), "tolerance": canonical_number(tol)})
            elif tol:
                score += Fraction(delta) / Fraction(tol)
        elif a["value"] != b["value"]:
            reasons.append({"field": field, "test": "mismatch", "light": a["value"], "master": b["value"]})
    state = ("mismatch" if any(r["test"] == "mismatch" for r in reasons)
             else "unknown" if reasons else "compatible")
    return {"master": master["path"], "state": state, "reasons": reasons, "distance": distances,
            "score": str(score) if state == "compatible" else None}


def assess(light, masters, kind, profile):
    candidates = [compare(light, m, kind, profile) for m in masters if m["kind"] == kind]
    good = [c for c in candidates if c["state"] == "compatible"]
    best_score = min((Fraction(c["score"]) for c in good), default=None)
    best = [c["master"] for c in good if Fraction(c["score"]) == best_score]
    if best:
        state = "tie" if len(best) > 1 else "assigned"
    elif any(c["state"] == "unknown" for c in candidates):
        state = "unknown"
    else:
        state = "missing"
    return {"state": state, "best": best, "candidates": candidates}


def audit(light_dirs, master_dirs, profile):
    errors, inventory = [], []
    lights = scan(light_dirs, "lights", profile, errors, inventory)
    masters = scan(master_dirs, "masters", profile, errors, inventory)
    if not lights:
        errors.append({"role": "lights", "path": None, "reason": "no classified light frames found"})
    groups, results, incomplete = {}, [], []
    for light in lights:
        outcomes = {}
        for kind in profile["required"]:
            outcome = assess(light, masters, kind, profile)
            outcomes[kind] = outcome
            if outcome["best"]:
                continue
            target = {f: light["facts"][f]["value"] for f in match_fields(kind, profile)}
            unknown_fields = [f for f, v in target.items() if v is None]
            if unknown_fields:
                incomplete.append({"light": light["path"], "kind": kind, "unknown_light_fields": unknown_fields})
                continue
            key = (kind, *target.values())
            if key not in groups:
                groups[key] = {"kind": kind, "target": target, "lights": [], "inspect_masters": []}
            group = groups[key]
            group["lights"].append(light["path"])
            group["inspect_masters"] = sorted(set(group["inspect_masters"]) |
                                             {c["master"] for c in outcome["candidates"] if c["state"] == "unknown"})
        results.append({"light": light["path"], "covered": all(o["best"] for o in outcomes.values()),
                        "masters": outcomes})
    shopping = sorted(groups.values(), key=lambda g: (-len(g["lights"]), g["kind"], tuple(g["target"].values())))
    counts = Counter(r["covered"] for r in results)
    return {"schema": "calframe-match/1", "profile": profile,
            "summary": {"ready": bool(results) and not errors and not counts[False], "lights": len(lights),
                        "covered": counts[True], "masters": len(masters), "problems": len(errors)},
            "lights": results, "needs": shopping, "inspect_lights": incomplete,
            "input_problems": errors, "inventory": inventory}


def readable(report):
    s, p = report["summary"], report["profile"]
    tolerances = p["tolerances"]
    lines = [f"CALFRAME MATCH   {'READY' if s['ready'] else 'ATTENTION'}",
             f"{s['covered']} of {s['lights']} lights covered   |   {s['masters']} classified masters   |   {p['name']}",
             f"Required: {', '.join(p['required'])}. Dark limits: ±{tolerances['exposure_s']} s, ±{tolerances['temperature_C']} °C.",
             "Candidate distance = |Δexposure| / exposure limit + |Δtemperature| / temperature limit.",
             "Exact constraints contribute zero. Equal best scores retain every candidate.", ""]
    for entry in report["lights"]:
        lines.append(f"{'COVERED' if entry['covered'] else 'GAP'}  {entry['light']}")
        for kind, result in entry["masters"].items():
            lines.append(f"  {kind:<5}  {result['state']:<8}  {', '.join(result['best'])}")
            for c in result["candidates"]:
                if c["state"] == "compatible":
                    if c["master"] in result["best"]:
                        lines.append(f"           score {c['score']}   {c['master']}")
                    continue
                msg = []
                for r in c["reasons"]:
                    if r["test"] == "unknown":
                        msg.append(f"{r['field']} unknown (light {r['light']}, master {r['master']})")
                    else:
                        detail = f"{r['field']} {r['light']} vs {r['master']}"
                        if "delta" in r:
                            detail += f" (delta {r['delta']}, limit {r['tolerance']})"
                        msg.append(detail)
                lines.append(f"           {c['state']}: {c['master']} — " + ", ".join(msg))
    if report["needs"]:
        lines.extend(["", "UNCOVERED MASTER TARGETS   ·   exact nominal settings grouped across lights"])
        for group in report["needs"]:
            spec = " ".join(f"{k}={v}" for k, v in group["target"].items())
            lines.append(f"  {len(group['lights'])} light(s)  {group['kind']}  {spec}")
            lines.append("    Affects " + ", ".join(group["lights"]))
            if group["inspect_masters"]:
                lines.append("    Verify header before acquisition: " + ", ".join(group["inspect_masters"]))
    for item in report["inspect_lights"]:
        lines.append(f"Inspect light {item['light']} for {item['kind']}: " + ", ".join(item["unknown_light_fields"]))
    for err in report["input_problems"]:
        lines.append(f"Input problem [{err['role']}] {err['path'] or ''}: {err['reason']}")
    return "\n".join(line.rstrip() for line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Exit 0 = covered, 1 = attention, 2 = invalid invocation or profile.")
    parser.add_argument("--lights", type=Path, required=True, help="light directory; searches recursively")
    parser.add_argument("--masters", type=Path, action="append", required=True, help="master directory; repeat to add libraries")
    parser.add_argument("--profile", type=Path, required=True, help="camera policy JSON (see sample/profile.json)")
    parser.add_argument("--format", choices=("text","json"), default="text")
    args = parser.parse_args(argv)
    try:
        report = audit([args.lights], args.masters, load_profile(args.profile))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"calframe: {exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else readable(report))
    return 0 if report["summary"]["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
