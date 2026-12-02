"""Audit unhinted glyph outlines against a font's vertical metrics."""
import argparse
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont, TTLibError
from fontTools.ttLib.tables._g_l_y_f import Glyph

POLICIES = ("win", "typo", "hhea")


def metric_windows(font):
    windows = {}
    if "OS/2" in font:
        os2 = font["OS/2"]
        if hasattr(os2, "usWinDescent"):
            windows["win"] = (os2.usWinAscent, -os2.usWinDescent, None)
        if hasattr(os2, "sTypoLineGap"):
            windows["typo"] = (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap)
    if "hhea" in font:
        hhea = font["hhea"]
        windows["hhea"] = (hhea.ascent, hhea.descent, hhea.lineGap)
    return windows


def encoding_labels(font):
    labels = defaultdict(set)
    symbols = defaultdict(set)
    if "cmap" in font:
        for table in font["cmap"].tables:
            if (table.platformID, table.platEncID) == (3, 0):
                for code, name in table.cmap.items():
                    symbols[name].add(f"0x{code:04X}")
            elif table.isUnicode() and table.format != 14:
                for code, name in table.cmap.items():
                    labels[name].add(code)
    unicode = {glyph: [f"U+{code:04X}" for code in sorted(values)]
               for glyph, values in labels.items()}
    return unicode, {name: sorted(values) for name, values in symbols.items()}


def measure(font, glyph_set, name):
    pen = BoundsPen(glyph_set, ignoreSinglePoints=True)
    components = []
    if "glyf" in font:
        glyf = font["glyf"]
        glyph = glyf[name]
        if glyph.isComposite():
            components = [part.glyphName for part in glyph.components]
            # Resolves both affine XY components and point-to-point attachments.
            coords, ends, flags = glyph.getCoordinates(glyf)
            glyph = Glyph()
            glyph.coordinates, glyph.endPtsOfContours, glyph.flags = coords, ends, flags
            glyph.numberOfContours = len(ends)
        glyph.draw(pen, glyf)
    else:
        glyph_set[name].draw(pen)
    return pen.bounds, components


def assess(name, metrics, glyphs):
    top, bottom, gap = metrics
    if top < bottom:
        raise ValueError(f"{name} window is inverted ({bottom} to {top})")
    findings = []
    for glyph in glyphs:
        above = max(0, glyph["y_max"] - top)
        below = max(0, bottom - glyph["y_min"])
        if above or below:
            findings.append({**glyph, "above": above, "below": below})
    findings.sort(key=lambda row: (-max(row["above"], row["below"]), row["gid"]))
    result = {"policy": name, "bottom": bottom, "top": top, "line_gap": gap,
              "count": len(findings), "findings": findings}
    if glyphs:
        high = max(glyphs, key=lambda glyph: glyph["y_max"])
        low = min(glyphs, key=lambda glyph: glyph["y_min"])
        if name == "win":
            result["covering_win_values"] = {
                "usWinAscent": max(top, math.ceil(high["y_max"])),
                "usWinDescent": max(-bottom, math.ceil(-low["y_min"])),
            }
        else:
            step = top - bottom + gap
            clearance = step + low["y_min"] - high["y_max"]
            result["line_pair"] = {"baseline_step": step, "upper_line_glyph": low["name"],
                                   "lower_line_glyph": high["name"],
                                   "vertical_clearance": clearance}
    return result


def audit(font, policy="all", requested=()):
    if "fvar" in font:
        raise ValueError("variable font: export a static instance at the design location to audit")
    if not any(tag in font for tag in ("glyf", "CFF ", "CFF2")):
        raise ValueError("font lacks supported glyf/CFF outlines")
    windows = metric_windows(font)
    policies = [p for p in POLICIES if p in windows] if policy == "all" else [policy]
    if not policies or any(p not in windows for p in policies):
        raise ValueError(f"requested metric window unavailable: {policy}")
    order = font.getGlyphOrder()
    wanted = set(requested)
    missing = wanted.difference(order)
    if missing:
        raise ValueError("unknown glyph: " + ", ".join(sorted(missing)))
    glyph_set = font.getGlyphSet()
    labels, symbols = encoding_labels(font)
    rows, empty = [], []
    for gid, name in enumerate(order):
        if wanted and name not in wanted:
            continue
        bounds, components = measure(font, glyph_set, name)
        if bounds is None:
            empty.append(name)
            continue
        rows.append({"gid": gid, "name": name, "codepoints": labels.get(name, []),
                     "windows_symbol_slots": symbols.get(name, []),
                     "components": components, "y_min": bounds[1], "y_max": bounds[3]})
    ignored = [tag.strip() for tag in ("COLR", "SVG ", "CBDT", "sbix", "EBDT") if tag in font]
    return {"family": font["name"].getDebugName(1) if "name" in font else None,
            "units_per_em": font["head"].unitsPerEm,
            "scope": sorted(wanted) if wanted else "all glyphs",
            "glyphs_scanned": len(rows) + len(empty), "outlined": len(rows), "empty": empty,
            "ignored_image_tables": ignored, "has_vdmx": "VDMX" in font,
            "use_typo_metrics": bool(font["OS/2"].fsSelection & 128) if "OS/2" in font else None,
            "unavailable_policies": [p for p in POLICIES if p not in windows],
            "policies": [assess(p, windows[p], rows) for p in policies]}


def display(report, limit):
    print(f"{report['family'] or '(unnamed)'} | {report['units_per_em']} units/em | "
          f"{report['outlined']}/{report['glyphs_scanned']} glyphs have contours")
    print(f"USE_TYPO_METRICS={report['use_typo_metrics']} | design units, unhinted outlines")
    if report["scope"] != "all glyphs":
        print("Selected glyphs: " + ", ".join(report["scope"]))
    if report["unavailable_policies"]:
        print("Unavailable metrics: " + ", ".join(report["unavailable_policies"]))
    if report["ignored_image_tables"]:
        print("Other imagery excluded: " + ", ".join(report["ignored_image_tables"]))
    if report["has_vdmx"]:
        print("VDMX present: matching device records can replace the Win window in GDI.")
    for block in report["policies"]:
        print(f"\n{block['policy'].upper()} [{block['bottom']}, {block['top']}] | "
              f"{block['count']} glyphs outside")
        for row in block["findings"][:limit]:
            labels = " ".join([*row["codepoints"], *("Symbol:" + v for v in row["windows_symbol_slots"])]) or "unencoded"
            components = ", ".join(row["components"])
            print(f"  {row['name']} ({labels}) y=[{row['y_min']:g}, {row['y_max']:g}] "
                  f"above={row['above']:g} below={row['below']:g}" +
                  (f" components=[{components}]" if components else ""))
        if block["count"] > limit:
            print(f"  {block['count'] - limit} more; use --format json for all findings.")
        if "covering_win_values" in block:
            cover = block["covering_win_values"]
            print(f"  To encompass audited outlines: usWinAscent={cover['usWinAscent']}, "
                  f"usWinDescent={cover['usWinDescent']}. Check the target renderer.")
        if "line_pair" in block:
            pair = block["line_pair"]
            print(f"  Baseline step {pair['baseline_step']:g} (lineGap {block['line_gap']:g}); "
                  f"upper {pair['upper_line_glyph']} / lower {pair['lower_line_glyph']}: "
                  f"signed vertical clearance {pair['vertical_clearance']:g}.")
    print("\nNegative clearance flags possible interline overlap. Recheck shaped text in the target app.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path, help="static OpenType font or collection")
    parser.add_argument("--face", type=int, help="zero-based face index in a TTC/OTC collection")
    parser.add_argument("--policy", choices=("all", *POLICIES), default="all")
    parser.add_argument("--glyph", action="append", default=[], help="limit scope to named glyph (repeatable)")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--limit", type=int, default=8, help="text rows per policy (default 8)")
    parser.add_argument("--fail-on-overflow", action="store_true", help="exit 1 for findings")
    args = parser.parse_args(argv)
    if args.limit < 0 or (args.face is not None and args.face < 0):
        parser.error("--limit and --face must be nonnegative")
    try:
        with args.font.open("rb") as stream:
            collection = stream.read(4) == b"ttcf"
            stream.seek(0)
            if collection != (args.face is not None):
                raise ValueError("supply --face INDEX for a collection only")
            with TTFont(stream, fontNumber=args.face if collection else -1) as font:
                report = audit(font, args.policy, args.glyph)
    except (OSError, TTLibError, ValueError, KeyError, IndexError, struct.error,
            AssertionError, AttributeError, EOFError, RecursionError) as exc:
        print(f"ascenderscope: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False))
    else:
        display(report, args.limit)
    return int(args.fail_on_overflow and any(block["count"] for block in report["policies"]))


if __name__ == "__main__":
    sys.exit(main())
