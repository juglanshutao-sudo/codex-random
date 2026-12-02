"""Compare before, V1 percentage export and current snap export using native cue pixels."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clearance import plan
from tools.probe_native import film, measure
from tools.native_profile import equal_paint, raster

ROOT = Path(__file__).resolve().parents[1]


def check(out):
    out.mkdir(parents=True, exist_ok=True)
    source = (ROOT / "examples/wrapping.vtt").read_text()
    data = json.loads((ROOT / "examples/wrapping.json").read_text())
    # Two V1 timing lines as independently reproduced in the long-sentence and wide-glyph review.
    older = "\n".join(line + " line:78% position:50%,center size:80% align:center" if "-->" in line
                      else line for line in source.split("\n"))
    export, decisions = plan(source, data)
    lower, lower_decisions = plan(source, {"regions": []})
    assert all(c["pose"] == "lower" for c in lower_decisions["cues"])
    with tempfile.TemporaryDirectory(prefix="clearance-wrapping-") as tmp:
        movie = Path(tmp) / "plain.webm"
        film(movie, 4)
        observations = {key: measure(vtt, movie, [1,3], out/key)
                        for key, vtt in [("source", source), ("v1", older), ("current", export), ("current-lower", lower)]}
    records = []
    for i, cue in enumerate(decisions["cues"]):
        images, record = [], {"cue": cue["id"], "pose": cue["pose"]}
        for label, observation in observations.items():
            s = observation["results"][i]
            record[label] = {"bbox_px": s["painted_bbox_px"], "screenshot": f"{label}/{s['screenshot']}"}
            images.append(raster(out / label / s["screenshot"], s["painted_bbox_px"]))
            record[label]["rgb_sha256"] = hashlib.sha256(images[-1].tobytes()).hexdigest()
        record["v1_full_reference_raster"] = equal_paint(images[0],images[1])
        record["current_full_reference_raster"] = equal_paint(images[0],images[2])
        record["lower_full_reference_raster"] = equal_paint(images[0],images[3])
        assert not record["v1_full_reference_raster"] and record["current_full_reference_raster"] and record["lower_full_reference_raster"], record
        records.append(record)
    checks = {"renderer": observations["source"]["renderer"], "viewport": [640,360], "records": records}
    (out/"comparison.json").write_text(json.dumps(checks,indent=2) + "\n")
    (out/"current.vtt").write_text(export)
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    check(parser.parse_args().destination)

