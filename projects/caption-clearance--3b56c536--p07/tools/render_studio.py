"""Check exported VTT in Chromium against marked regions on a synthetic video."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clearance import plan
from probe_native import film, measure

ROOT = Path(__file__).resolve().parents[1]


def verify_native(destination):
    data = json.loads((ROOT / "examples/studio.json").read_text())
    exported, report = plan((ROOT / "examples/studio.vtt").read_text(), data)
    colors = ["0x3c7d76", "0xa36148", "0x67507a"]
    filters = []
    for region, color in zip(data["regions"], colors):
        x, y, right, bottom = region["rect"]
        start, end = (region[key] / 1000 for key in ("start_ms", "end_ms"))
        filters.append(f"drawbox=x={x}*iw:y={y}*ih:w={(right-x)}*iw:h={(bottom-y)}*ih:"
                       f"color={color}:t=fill:enable='gte(t,{start})*lt(t,{end})'")
    with tempfile.TemporaryDirectory(prefix="clearance-studio-") as temporary:
        movie = Path(temporary) / "marks.webm"
        film(movie, 16, ",".join(filters))
        result = measure(exported, movie, [2, 6, 9, 11.5, 15], destination)
    lookup = {cue["id"]: cue for cue in report["cues"]}
    for sample in result["results"]:
        ms = int(1000 * sample["seconds"])
        expected = [cue["id"] for cue in report["cues"] if cue["start_ms"] <= ms < cue["end_ms"]]
        assert sorted(sample["active_ids"]) == sorted(expected), sample
        samples = []
        for identifier in sample["active_ids"]:
            cue = lookup[identifier]
            placement = next((p for p in cue["candidates"] if p["pose"] == cue["pose"]), None)
            if placement:
                rect = placement["rect"]
                band = "upper" if (rect[1] + rect[3]) / 2 < 0.5 else "lower"
                actual = sample["painted_bands_px"][band]
                predicted = [v * (640 if i % 2 == 0 else 360) for i, v in enumerate(rect)]
                contained = all(x >= y for x, y in zip(actual[:2], predicted[:2])) and all(
                    x <= y for x, y in zip(actual[2:], predicted[2:]))
                assert contained, (sample, identifier, actual, predicted)
            else:
                assert len(expected) == 1
                actual, predicted = sample["painted_bbox_px"], None
            assert actual is not None
            touched = []
            for r in data["regions"]:
                if r["start_ms"] <= ms < r["end_ms"]:
                    l, t, right, b = r["rect"]
                    if actual[0] < right*640 and actual[2] > l*640 and actual[1] < b*360 and actual[3] > t*360:
                        touched.append(r["label"])
            assert bool(touched) == (cue["status"] == "review"), (identifier, touched)
            samples.append({"cue": identifier, "predicted_envelope_px": predicted,
                            "observed_paint_px": actual, "paint_intersects": touched})
        sample["checks"] = samples
    # Calibration text from the V0 run is far narrower than its 80% layout envelope.
    # This narrow ankle-height box lies inside the envelope, to the left of the paint.
    v0 = json.loads((ROOT / "evidence/v0/measurements.json").read_text())
    painted = v0["results"][1]["painted_bbox_px"]
    obstacle = [0.12, 0.79, 0.16, 0.82]
    _, conservative = plan((ROOT / "evidence/v0/input.vtt").read_text(),
                           {"regions": [{"label": "Left margin", "start_ms": 2000, "end_ms": 4000,
                                         "rect": obstacle}]})
    assert conservative["cues"][1]["status"] == "review" and painted[0] > obstacle[2]*640
    result["conservative_counterexample"] = {"cue": "lower in V0 calibration", "rect": obstacle,
                                             "planner": "review", "measured_paint_px": painted,
                                             "native_paint_intersection_px2": 0}
    (destination / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path)
    summary = verify_native(cli.parse_args().destination)
    print(summary["renderer"], len(summary["results"]), "native seek checks passed")
