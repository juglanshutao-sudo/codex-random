"""P02 macrostate-memory command-line entry point."""
import argparse
import json
from pathlib import Path
from experiment import analyze
from model import generated, initial_distribution, validate


def main():
    parser = argparse.ArgumentParser(description="Predict macrostate paths from grouped microstates.")
    actions = parser.add_subparsers(dest="action", required=True)
    run = actions.add_parser("run", help="evaluate one synthetic or JSON chain")
    run.add_argument("--input", type=Path, help="JSON object with matrix, groups and optional initial")
    run.add_argument("--mix", type=float, default=.05)
    run.add_argument("--contrast", type=float, default=.9)
    run.add_argument("--balance", type=float, default=.5)
    run.add_argument("--initial", choices=["stationary","point"], help="override the input initial")
    run.add_argument("--lengths", nargs="+", type=int, default=[100,1000,10000])
    run.add_argument("--lags", nargs="+", type=int, default=[2,3], help="stationary CK comparisons, 1 through 64")
    run.add_argument("--seed", type=int, default=20261202)
    run.add_argument("--horizon", type=int, default=25, help="scored targets per independent episode")
    run.add_argument("--test-episodes", type=int, default=192)
    suite = actions.add_parser("suite", help="run the full preregistered experiment and render results")
    suite.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "suite":
            from suite import run_suite
            run_suite(args.out)
            return
        if args.input:
            config = json.loads(args.input.read_text())
            if not isinstance(config,dict):
                raise ValueError("JSON input must be an object")
            p, g = validate(config["matrix"], config["groups"])
            start = config.get("initial","stationary")
        else:
            p, g = generated(args.mix,args.contrast,args.balance)
            start = "stationary"
        rho = initial_distribution(args.initial or start,p)
        if args.horizon < 1:
            raise ValueError("horizon must be positive")
        doc = analyze(p,g,rho,args.lengths,args.seed,args.horizon,args.test_episodes,args.lags)
        print(json.dumps(doc, indent=2, allow_nan=False))
    except (KeyError, OSError, ValueError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
