"""Replay the classroom correction using only public CLI entry points."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    raw = subprocess.check_output([sys.executable, "-B", str(ROOT/"studio.py"), *map(str,args)])
    return json.loads(raw)


def replay(out):
    out.mkdir(parents=True,exist_ok=True)
    original = ROOT/"examples/lesson.csv"
    first = out/"model.json"
    revised = out/"corrected.csv"
    second = out/"corrected-model.json"
    before = cli("train",original,first)
    pred = cli("predict",first,2)
    explanation = cli("explain",first,original,"loaded-17-train-0007")
    edit = cli("revise",original,"loaded-17-train-0007",12,revised)
    after = cli("train",revised,second)
    new_pred = cli("predict",second,2)
    new_exp = cli("explain",second,revised,"loaded-17-train-0007")
    score = cli("score",first,ROOT/"evidence/raw/loaded-17-test.csv")
    evidence = dict(edit=edit, original_training_sha256=before["training_sha256"],
                    revised_training_sha256=after["training_sha256"],
                    original_p12=pred["outcomes"][-1]["probability"],
                    revised_p12=new_pred["outcomes"][-1]["probability"],
                    original_explanation=explanation, revised_explanation=new_exp,
                    original_holdout=score)
    (out/"replay.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(f"round {edit['id']}: {edit['old_total']} -> {edit['new_total']}")
    print(f"P(S2=12): {evidence['original_p12']:.6f} -> {evidence['revised_p12']:.6f}")
    print(f"original holdout mean NLL: {score['nll_nats_per_record']:.6f} nats/round")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    replay(parser.parse_args().output)
