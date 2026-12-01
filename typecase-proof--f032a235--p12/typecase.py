#!/usr/bin/env python3
"""Make and reopen a fixed-input OpenType kerning proof."""
import argparse
from functools import lru_cache
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from fontTools.ttLib import TTFont, TTLibError
from fontTools.pens.boundsPen import BoundsPen
from fontTools.unicodedata import script
from engine import Engine
from paper import make_pdf


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def validate(config):
    required = {"version", "font", "sha256", "size_pt", "script", "direction",
                "language", "features", "words"}
    if not isinstance(config, dict) or set(config) != required:
        raise ValueError("invalid session fields; use an init-generated session")
    if type(config["version"]) is not int or config["version"] != 1:
        raise ValueError("unsupported session version")
    if config["script"] != "Latn" or config["direction"] != "ltr":
        raise ValueError("this proof supports Latn / ltr")
    size = config["size_pt"]
    if type(size) not in (int, float) or not math.isfinite(size) or not 8 <= size <= 60:
        raise ValueError("size must be 8 to 60 pt")
    if not isinstance(config["font"], str) or not config["font"]:
        raise ValueError("font path must be a nonempty string")
    if not isinstance(config["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", config["sha256"]):
        raise ValueError("invalid font digest")
    lang = config["language"]
    if not isinstance(lang, str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang):
        raise ValueError("expected language such as en, de or en-GB")
    features = config["features"]
    if not isinstance(features, dict) or any(
        not re.fullmatch(r"[A-Za-z0-9]{4}", k) or k == "kern" or type(v) is not int or v not in (0, 1)
        for k, v in features.items()
    ):
        raise ValueError("features must be four-character tags with values 0 or 1; kern is controlled by the proof")
    words = config["words"]
    if not isinstance(words, list) or not 1 <= len(words) <= 128:
        raise ValueError("supply 1 to 128 specimens")
    for word in words:
        if not isinstance(word, str) or not 1 <= len(word) <= 64 or not word.strip():
            raise ValueError("each specimen must contain visible text and fit 64 code points")
        if any(not ch.isprintable() or script(ch) not in {"Latn", "Zyyy", "Zinh"} for ch in word):
            raise ValueError(f"expected single-line Latin text with common punctuation or combining marks: {word!r}")


def initialize(args):
    features = {}
    for expr in args.feature:
        match = re.fullmatch(r"([A-Za-z0-9]{4})=([01])", expr)
        if not match:
            raise ValueError(f"invalid feature {expr!r}; try liga=0")
        tag, value = match.groups()
        if tag in features:
            raise ValueError(f"duplicate feature {tag}")
        features[tag] = int(value)
    config = dict(version=1, font=os.path.relpath(args.font.resolve(), args.session.parent.resolve()),
                  sha256=digest(args.font.read_bytes()), size_pt=args.size, language=args.language,
                  features=features, script="Latn", direction="ltr",
                  words=args.words.read_text(encoding="utf-8").splitlines())
    validate(config)
    # An existing proof or source file must survive accidental path reuse.
    with args.session.open("x", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Saved {args.session} with {len(config['words'])} specimens")


def union(bounds):
    if not bounds:
        return None
    return [min(b[0] for b in bounds), min(b[1] for b in bounds),
            max(b[2] for b in bounds), max(b[3] for b in bounds)]


def measure(config, raw, tt, glyph_set):
    hb = Engine()
    order = tt.getGlyphOrder()

    @lru_cache(maxsize=None)
    def bounds(name):
        pen = BoundsPen(glyph_set)
        glyph_set[name].draw(pen)
        return pen.bounds

    report = dict(format="typecase-metrics/1", font_name=tt["name"].getDebugName(4) or "Untitled",
                  sha256=config["sha256"], size_pt=config["size_pt"], harfbuzz=hb.version,
                  language=config["language"], script="Latn", direction="ltr", features=config["features"],
                  cluster_unit="UTF-8 bytes", measurement_unit="font design units", samples=[])
    with hb.open(raw) as (font, upem):
        if upem != tt["head"].unitsPerEm:
            raise ValueError("font units disagree between shaper and outline reader")
        report["upem"] = upem
        for word in config["words"]:
            item = dict(text=word)
            for k, state in enumerate(("off", "on")):
                run = hb.run(font, word, config["language"], dict(config["features"], kern=k))
                for glyph in run["glyphs"]:
                    name = order[glyph["gid"]]
                    glyph["name"] = name
                    box = bounds(name)
                    gx, gy = glyph["origin"]
                    glyph["ink_bounds"] = [box[0]+gx, box[1]+gy, box[2]+gx, box[3]+gy] if box else None
                run["ink_bounds"] = union([g["ink_bounds"] for g in run["glyphs"] if g["ink_bounds"]])
                if not run["ink_bounds"]:
                    raise ValueError(f"no printable outlines in {word!r}")
                item[state] = run
            off, on = item["off"], item["on"]
            item["advance_delta"] = [b-a for a, b in zip(off["advance"], on["advance"])]
            a = [(g["gid"], g["cluster"]) for g in off["glyphs"]]
            b = [(g["gid"], g["cluster"]) for g in on["glyphs"]]
            item["origin_deltas"] = [[q-p for p, q in zip(g["origin"], h["origin"])]
                                     for g, h in zip(off["glyphs"], on["glyphs"])] if a == b else None
            report["samples"].append(item)
    return report


def render(args):
    config = json.loads(args.session.read_text(encoding="utf-8"))
    validate(config)
    font_path = (args.session.parent / config["font"]).resolve()
    raw = font_path.read_bytes()
    if digest(raw) != config["sha256"]:
        raise ValueError("font SHA-256 mismatch; restore the recorded font or initialize a new session")
    if raw[:4] not in (b"\0\1\0\0", b"OTTO", b"true"):
        raise ValueError("expected standalone static TTF or OTF")
    out = args.out.resolve()
    if out.exists():
        raise ValueError(f"output already exists: {out}")
    with TTFont(io.BytesIO(raw)) as tt:
        if "fvar" in tt or not ("glyf" in tt or "CFF " in tt):
            raise ValueError("expected static quadratic or CFF outlines")
        if any(tag in tt for tag in ("COLR", "SVG ", "sbix", "CBDT")):
            raise ValueError("color fonts are outside the monochrome proof scope")
        glyphs = tt.getGlyphSet()
        report = measure(config, raw, tt, glyphs)
        stage = Path(tempfile.mkdtemp(prefix=".typecase-", dir=out.parent))
        try:
            make_pdf(stage / "proof.pdf", report, glyphs)
            write_json(stage / "metrics.json", report)
            write_json(stage / "session.json", dict(config, font=os.path.relpath(font_path, out)))
            stage.rename(out)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    print(f"{len(report['samples'])} specimens | {report['font_name']} | HarfBuzz {report['harfbuzz']}")
    for item in report["samples"]:
        print(f"{item['advance_delta'][0]:+6} u  {item['text']}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    init = subs.add_parser("init", help="record a font, UTF-8 word list and print size")
    init.add_argument("--font", type=Path, required=True)
    init.add_argument("--words", type=Path, required=True)
    init.add_argument("--size", type=float, default=40)
    init.add_argument("--language", default="en")
    init.add_argument("--feature", action="append", default=[])
    init.add_argument("--session", type=Path, required=True)
    run = subs.add_parser("render", help="reopen a session and export a new proof folder")
    run.add_argument("session", type=Path)
    run.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        (initialize if args.command == "init" else render)(args)
    except (OSError, ValueError, TTLibError) as exc:
        cli.exit(2, f"typecase: {exc}\n")


if __name__ == "__main__":
    main()
