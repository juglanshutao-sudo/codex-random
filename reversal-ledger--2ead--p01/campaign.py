"""Rebuild the four predetermined synthetic experiments from the example input."""
import argparse
import json
from pathlib import Path
from ledger import analyze

HERE = Path(__file__).resolve().parent
CONDITIONS = {"complete": {}, "drop-1-3": {"drop": [[1,3]]},
              "noise-plus": {"perturb": [[1,3,6]]}, "noise-minus": {"perturb": [[1,3,-6]]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    source = json.loads((HERE/"examples/nested.json").read_text())
    summary = {}
    for name, edits in CONDITIONS.items():
        report = analyze(dict(source, **edits))
        summary[name] = report["metrics"]
        (args.output/(name+".json")).write_text(json.dumps(report, indent=2)+"\n")
    (args.output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
