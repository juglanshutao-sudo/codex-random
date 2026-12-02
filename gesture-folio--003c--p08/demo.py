"""Run the offline, reproducible correction workflow in a fresh directory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path,help="fresh or empty destination; contains the database and both model versions")
    args = p.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        p.error("choose an empty output directory")
    db = out/"gestures.db"
    initial,updated = out/"initial.json",out/"corrected.json"
    ex = ROOT/"examples"
    def cli(*args):
        r = subprocess.run([sys.executable,"-B",ROOT/"folio.py",*map(str,args)],check=True,
                           text=True,capture_output=True)
        return json.loads(r.stdout)
    cli("import",db,ex/"training.json")
    before = cli("train",db,initial)
    ordinary = cli("predict",initial,ex/"turn.json","--log",db)
    uncertain = cli("predict",initial,ex/"wide-turn.json","--log",db,"--writer","d")
    unrelated = cli("predict",initial,ex/"foldback.json","--log",db,"--writer","d")
    pending = cli("review",db)
    viewed = cli("inspect",db,uncertain["event"])
    cli("resolve",db,uncertain["event"],"--label","turn")
    cli("resolve",db,unrelated["event"],"--unknown")
    after = cli("train",db,updated)
    fresh_baseline = cli("predict",initial,ex/"new-wide-turn.json")
    fresh_corrected = cli("predict",updated,ex/"new-wide-turn.json")
    unknown_again = cli("predict",updated,ex/"foldback.json")
    def summary(r):
        return {"decision":r["decision"],"label":r["label"],"nearest":r["ranking"][0]["label"],
                "distance":round(r["ranking"][0]["distance"],6),
                "limit":round(r["ranking"][0]["limit"],6),"reasons":r["reasons"]}
    print(json.dumps({
        "imported":before["samples"],"initial_model":before["model_sha256"],
        "ordinary_turn":summary(ordinary),"wide_turn_before_correction":summary(uncertain),
        "foldback_before_review":summary(unrelated),"initial_queue":pending,
        "original_points_recovered":viewed["points"] == json.loads((ex/"wide-turn.json").read_text()),
        "corrected_model":after["model_sha256"],"new_training_size":after["samples"],
        "independent_wide_turn_before":summary(fresh_baseline),"independent_wide_turn_after":summary(fresh_corrected),
        "foldback_after":summary(unknown_again),"remaining_queue":cli("review",db),
    },ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
