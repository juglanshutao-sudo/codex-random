"""Stock Ledger – plan, verify, or print cuts for finite linear stock."""
import argparse
import json
from pathlib import Path
from certificate import make_certificate, sheet, verify
from stock import MAX_BUDGET, load_json, read_job, search


def read(path):
    return load_json(path.read_text(encoding="utf-8"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)
    for name, help_text in (("plan", "write a complete result as JSON on stdout"),
                            ("verify", "audit cut positions and reproduce search status"),
                            ("sheet", "print an audited bench sheet on stdout")):
        parser = subs.add_parser(name, help=help_text)
        parser.add_argument("job", type=Path)
        if name == "plan":
            parser.add_argument("--budget", type=int, default=100000)
        else:
            parser.add_argument("certificate", type=Path)
            parser.add_argument("--replay-limit", type=int, default=MAX_BUDGET)
    args = p.parse_args()
    try:
        job = read_job(read(args.job))
        if args.command == "plan":
            plan, report = search(job, args.budget)
            result = make_certificate(job, plan, report)
            verify(job, result, replay=False)
            print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        else:
            cert = read(args.certificate)
            status = verify(job, cert, replay_limit=args.replay_limit)
            if args.command == "sheet":
                print(sheet(job, cert))
            else:
                print(f"Verified {status}: search reproduced; " +
                      ("all board coordinates, quantities and material totals checked." if cert["boards"] is not None
                       else "no complete cut sheet claimed."))
    except (ValueError, OSError, RecursionError) as error:
        p.exit(2, f"stock-ledger: {error}\n")


if __name__ == "__main__":
    main()
