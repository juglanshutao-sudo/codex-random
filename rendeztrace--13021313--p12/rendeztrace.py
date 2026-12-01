"""RendezTrace command-line entry point."""
import argparse
import json
import sys
from pathlib import Path

from language import parse
from replay import replay
from search import explore, heads


def json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def describe(program, certificate, verified=False):
    rows = replay(program, certificate)
    if verified:
        print("verified | counter order:", ", ".join(program.names))
    print(f"{certificate['outcome']} in {len(certificate['events'])} rendezvous")
    for step, event, positions in rows:
        print(f"  {step}. {event['send']} -> {event['receive']} on {event['channel']}  pc={list(positions)}")
    for name, index, operation in heads(program, certificate["pc"]):
        print(f"  blocked: {name} at action {index} ({operation})")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explore finite zero-buffer channel protocols.")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="inspect reachable outcomes")
    analyze.add_argument("--json", action="store_true", help="emit the labeled state graph and witnesses")
    witness = commands.add_parser("witness", help="emit one shortest terminal certificate as JSON")
    check = commands.add_parser("replay", help="verify a certificate against its source")
    for command in (analyze, witness, check):
        command.add_argument("script", type=Path)
    for command in (analyze, witness):
        command.add_argument("--limit", type=int, default=10000, help="maximum stored states (default 10000)")
    witness.add_argument("outcome", choices=("deadlock", "complete"))
    check.add_argument("certificate", type=Path)
    args = parser.parse_args(argv)
    try:
        program = parse(args.script.read_text(encoding="utf-8"))
        if args.command == "replay":
            certificate = json.loads(args.certificate.read_text(encoding="utf-8"), object_pairs_hook=json_object)
            describe(program, certificate, verified=True)
            return 0
        report = explore(program, args.limit)
        truncated = report["search"] == "truncated"
        if args.command == "witness":
            certificate = report["witnesses"][args.outcome]
            if certificate is None:
                reason = "unknown within state limit" if truncated else "unreachable"
                print(f"{args.outcome}: {reason}", file=sys.stderr)
                return 3 if truncated else 1
            print(json.dumps(certificate, indent=2))
            return 0
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"{report['search']} | {len(report['nodes'])} states | {len(report['edges'])} retained edges"
                  f" | {report['omitted_edges']} omitted edges")
            print("counter order:", ", ".join(program.names))
            for outcome, certificate in report["witnesses"].items():
                if certificate is None:
                    print(f"{outcome}: {'unknown within state limit' if truncated else 'unreachable'}")
                else:
                    describe(program, certificate)
        return 3 if truncated else 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
