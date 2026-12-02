"""Compare cue timing, authored synthesis controls and peaks in two compiled takes."""
import argparse
import json
from pathlib import Path


def compare(before, after):
    if before["sample_rate"] != after["sample_rate"]:
        raise ValueError("takes must share a sample clock")
    left = {c["id"]:c for c in before["cues"]}
    right = {c["id"]:c for c in after["cues"]}
    changes = []
    controls = ("voice", "gain", "pan", "pan_end", "ms", "at", "from", "offset")
    for name in sorted(left.keys() | right.keys()):
        if name not in left or name not in right:
            changes.append(dict(id=name, change="added" if name in right else "removed"))
            continue
        a, b = left[name], right[name]
        fields = [key for key in controls if a.get(key) != b.get(key)]
        start = b["start_frame"]-a["start_frame"]
        end = b["end_frame"]-a["end_frame"]
        peak_delta = b["pre_bus_peak"]*after["master_gain"] - a["pre_bus_peak"]*before["master_gain"]
        if fields or start or end or peak_delta or a["peak_frame"] != b["peak_frame"]:
            changes.append(dict(id=name, edited_controls=fields, start_delta_frames=start,
                                end_delta_frames=end, post_bus_peak_delta=peak_delta,
                                old_peak_frame=a["peak_frame"], new_peak_frame=b["peak_frame"]))
    return dict(sample_rate=before["sample_rate"], master_gain_before=before["master_gain"],
                master_gain_after=after["master_gain"], changed_cues=changes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(*(json.loads((p/"timeline.json").read_text()) for p in (args.before,args.after)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"take comparison: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
