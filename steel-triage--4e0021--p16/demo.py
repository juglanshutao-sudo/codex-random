"""Replay a complete review through separate CLI processes into a fresh directory."""
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args):
    result = subprocess.run(
        [sys.executable, str(ROOT/"steel.py"), *map(str, args)],
        capture_output=True, text=True, check=True,
        env={**os.environ,"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1"}
    )
    return json.loads(result.stdout)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python demo.py NEW_DIRECTORY")
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    model = out/"fit"
    db = out/"queue.sqlite"
    fit_report = run("train", model)
    result = run("ingest",db,model/"model.json",model/"example.csv")
    with (model/"example.csv").open() as f:
        ident = next(csv.DictReader(f))["case_id"]
    before = run("show",db,ident)
    # Scripted edits exercise amendment mechanics, without posing as human labels.
    original = before["prediction"]["ranking"][0][0]
    alternate = before["prediction"]["ranking"][1][0]
    run("review",db,ident,"--revision",0,"--label",alternate,"--note","Scripted example: reassigned to runner-up.")
    run("review",db,ident,"--revision",1,"--label",original,"--note","Scripted example: second review restores first choice.")
    repeat = run("ingest",db,model/"model.json",model/"example.csv")
    after = run("show",db,ident)
    exported = run("export",db,out/"review.csv")
    assert before["prediction"] == after["prediction"] and after["revision"] == 2
    (out/"case.json").write_text(json.dumps(after, indent=2)+"\n")
    print(json.dumps(dict(training=fit_report,imported=result,reimported=repeat,
                          reopened_case=ident,history=after["review_history"],exported=exported),indent=2))


if __name__ == "__main__":
    main()
