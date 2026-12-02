"""Create a local review session from real UW strokes, separately from evaluation."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from evaluate import KNOWN, dataset
from folio import load_model
from recognizer import recognize

ROOT = Path(__file__).resolve().parent


def replay(archive, out):
    training, testing = dataset(archive)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("choose an empty output directory")

    def cli(*args, data=None):
        output = subprocess.check_output(
            [sys.executable, "-B", ROOT / "folio.py", *map(str, args)],
            input=json.dumps(data) if data is not None else None, text=True)
        return json.loads(output)

    db = out / "session.db"
    original = out / "before.json"
    updated = out / "after.json"
    cli("import", db, "-", data=training)
    before = cli("train", db, original)
    model, _ = load_model(original)
    # Expose the first actual review candidates in archive order; no sample is
    # selected based on a post-correction score. Aggregate metrics stay untouched.
    positive = next(row for row in testing if row["label"] == "arrow" and
                    recognize(model, row["points"])["decision"] == "review")
    unknown = next(row for row in testing if row["label"] not in KNOWN and
                   recognize(model, row["points"])["decision"] == "review")
    events = []
    for row in (positive, unknown):
        r = cli("predict", original, "-", "--log", db, "--writer", row["writer"], data=row["points"])
        events.append({"source": row["id"], "ground_truth": row["label"], "event": r["event"],
                       "decision": r["decision"], "nearest": r["ranking"][0]["label"], "reasons": r["reasons"]})
    cli("resolve", db, events[0]["event"], "--label", positive["label"])
    cli("resolve", db, events[1]["event"], "--unknown")
    after = cli("train", db, updated)
    # This is explicitly the corrected stroke, not independent test accuracy.
    rerun = cli("predict", updated, "-", data=positive["points"])
    return {"before": before, "events": events, "after": after,
            "corrected_stroke_replay": {"decision": rerun["decision"], "label": rerun["label"],
                                        "matched_template": rerun["ranking"][0]["template"]},
            "pending": cli("review", db)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(replay(args.archive, args.output), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"replay: {exc}\n")
