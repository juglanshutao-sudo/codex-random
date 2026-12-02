"""Reopen fonts and independently check Unicode aliases, data splits, and review errors."""
from collections import defaultdict
import gzip
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

PROJECT = Path(__file__).resolve().parents[1]
WORKFONT = PROJECT / "evidence/run/workfont.ttf"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def invoke(*args, expected=0):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1")
    result = subprocess.run(
        [sys.executable, "-B", *map(str, args)], cwd=PROJECT, env=env,
        capture_output=True, text=True,
    )
    if result.returncode != expected:
        raise AssertionError((args, result.returncode, result.stderr))
    return result


def actual_anchors(font_path):
    """Read Latin default-language mark-to-base records directly from the font."""
    with TTFont(font_path) as font:
        table = font["GPOS"].table
        scripts = {r.ScriptTag: r.Script for r in table.ScriptList.ScriptRecord}
        lang = (scripts.get("latn") or scripts["DFLT"]).DefaultLangSys
        mark = font.getBestCmap()[0x301]
        result = {}
        for feature_id in lang.FeatureIndex:
            record = table.FeatureList.FeatureRecord[feature_id]
            if record.FeatureTag != "mark":
                continue
            for index in record.Feature.LookupListIndex:
                lookup = table.LookupList.Lookup[index]
                for sub in lookup.SubTable:
                    if lookup.LookupType == 9:
                        sub = sub.ExtSubTable
                    if not hasattr(sub, "BaseArray") or mark not in sub.MarkCoverage.glyphs:
                        continue
                    slot = sub.MarkCoverage.glyphs.index(mark)
                    klass = sub.MarkArray.MarkRecord[slot].Class
                    for name, base in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
                        point = base.BaseAnchor[klass]
                        if point:
                            result[name] = [point.XCoordinate, point.YCoordinate]
        return result


def check_alias(scratch):
    src = scratch / "alias.ttf"
    with TTFont(WORKFONT) as font:
        for cmap in font["cmap"].tables:
            if cmap.isUnicode() and cmap.format in (4, 12):
                cmap.cmap[0xE123] = "q"
        font.save(src)
    model, review, proof = (scratch / name for name in ("model", "review", "proof"))
    invoke("markseat.py", "train", src, model)
    invoke("markseat.py", "suggest", src, model / "model.json.gz", review, "q")
    proposal = load(review / "proposal.json")
    assert proposal["rows"][0]["codepoint"] == "U+0071"
    choices = load(review / "decisions.json")
    choices["decisions"] = [{"glyph": "q", "action": "correct", "xy": [317, 540]}]
    manual = scratch / "choices.json"
    manual.write_text(json.dumps(choices), encoding="utf-8")
    invoke("markseat.py", "publish", src, review / "proposal.json", manual, proof)
    with TTFont(proof / "proof.ttf") as font:
        cmap = font.getBestCmap()
        assert cmap[0x71] == cmap[0xE123] == "q"
    assert actual_anchors(proof / "proof.ttf") == {"q": [317, 540]}
    check = load(proof / "receipt.json")["checks"]["q"]
    assert check["codepoint"] == "U+0071" and check["placed"] == [317, 540]
    print("both q mappings retained; proof anchor [317, 540]")


def check_partition(training, calibration, heldout):
    with gzip.open(training / "model.json.gz", "rt", encoding="utf-8") as stream:
        refs = json.load(stream)["refs"]
    sections = (refs, calibration, heldout)
    groups = [{r.get("split_group", r["group"]) for r in rows} for rows in sections]
    with TTFont(WORKFONT) as font:
        contours = font["glyf"]
        def outline(glyph_name):
            glyph = contours[glyph_name]
            key = (list(glyph.coordinates), list(glyph.endPtsOfContours), list(glyph.flags))
            return hashlib.sha256(repr(key).encode()).digest()
        outlines = [{outline(r["glyph"]) for r in rows} for rows in sections]
    for first, second in itertools.combinations(range(3), 2):
        assert not groups[first] & groups[second]
        assert not outlines[first] & outlines[second]
    sizes = [(len(rows), len(group)) for rows, group in zip(sections, groups)]
    assert sizes == [(325, 179), (74, 56), (133, 64)]
    print("glyphs and disjoint families", sizes)


def check_calibration(calibration, policy):
    for band in ("near", "medium", "far"):
        families = defaultdict(list)
        for row in calibration:
            if row["band"] == band:
                families[row["group"]].append(row)
        def mean_error(method):
            return statistics.mean(statistics.mean(r[method + "_em"] for r in family)
                                   for family in families.values())
        choice = min(("geometry", "model"), key=mean_error)
        peaks = sorted(max(r[choice + "_em"] for r in family) for family in families.values())
        tail = peaks[math.ceil(0.8 * (len(peaks) - 1))]
        item = policy["bins"][band]
        assert len(families) == item["groups"] and choice == item["method"]
        assert math.isclose(tail, item["tail_em"], abs_tol=1e-12)


def check_errors(training, name, raw_file, font_path, expected):
    source = actual_anchors(font_path)
    with TTFont(font_path) as font:
        units = font["head"].unitsPerEm
    observations = {r["glyph"]: r for r in load(training / raw_file)}
    results = []
    for entry in load(training / ("priority-" + name + "-rows.json")):
        row = observations[entry["glyph"]]
        truth = source[entry["glyph"]]
        assert row["target"] == truth
        xy = row["model_xy"] if entry["recommendation"] == "model" else row["base_xy"]
        error = math.dist(list(map(round, xy)), truth) / units
        assert math.isclose(error, entry["selected_error_em"], abs_tol=1e-12)
        results.append((entry["review_first"], error))
    actual = (len(results), sum(flag for flag, _ in results),
              sum(flag and error > .05 for flag, error in results),
              sum(not flag and error > .05 for flag, error in results),
              sum(not flag and error > .08 for flag, error in results))
    assert actual == expected, (name, actual, expected)
    print(name, "total / flagged / captured / missed at .05 / missed at .08", actual)


def main():
    with tempfile.TemporaryDirectory(prefix="markseat-review-") as directory:
        scratch = Path(directory)
        check_alias(scratch)
        workflow = scratch / "calibrated"
        invoke("review_demo.py", workflow)
        training = workflow / "training"
        calibration = load(training / "calibration.json")
        check_partition(training, calibration, load(training / "heldout.json"))
        check_calibration(calibration, load(training / "policy.json"))
        check_errors(training, "heldout", "heldout.json", WORKFONT, (133, 73, 24, 9, 5))
        check_errors(training, "style", "style-rows.json", PROJECT / "examples/NotoSerif-Regular.ttf",
                     (528, 198, 52, 25, 9))
        blocked = scratch / "unconfirmed-proof"
        error = invoke("markseat.py", "publish", WORKFONT, workflow / "review/proposal.json",
                       workflow / "unreviewed.json", blocked, expected=2)
        assert "J" in error.stderr and not blocked.exists()
        anchors = actual_anchors(workflow / "final/proof.ttf")
        assert anchors == {"F": [296, 714], "J": [137, 714], "q": [292, 546]}
        print("reopened calibrated proof", anchors)


if __name__ == "__main__":
    main()
