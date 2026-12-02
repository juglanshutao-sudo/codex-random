#!/usr/bin/env python3
"""Generate and save a reproducible foldover design diagnosis."""
import argparse
import json
from pathlib import Path
import sys
from bench import experiment


def main():
    p = argparse.ArgumentParser(description="Diagnose an augmented fractional factorial design.")
    p.add_argument("config", type=Path, help="JSON design specification; see examples/")
    p.add_argument("-o","--output",type=Path, help="write JSON report to a file")
    args = p.parse_args()
    try:
        spec = json.loads(args.config.read_text(encoding="utf8"))
        if not isinstance(spec, dict):
            raise ValueError("configuration must be a JSON object")
        report = experiment(spec)
        body = json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        if args.output:
            args.output.write_text(body,encoding="utf8")
        else:
            sys.stdout.write(body)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        p.exit(2,f"foldover: {exc}\n")


if __name__ == "__main__":
    main()
