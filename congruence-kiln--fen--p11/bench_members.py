"""Measure chain certificates. Can also run from a frozen V1 checkout with its modules."""
import argparse
import json
from pathlib import Path
import sys

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--implementation", type=Path, default=Path(__file__).parent)
    args = cli.parse_args()
    sys.path.insert(0, str(args.implementation.resolve()))
    from syntax import parse
    from solver import solve
    from replay import verify
    print("premises,steps,bytes")
    for n in (80, 160, 320, 640):
        p = parse("".join(f"x{i}=x{i+1}\n" for i in range(n)) + "? x0=x0\n")
        cert = solve(p)
        verify(p, cert)
        length = len((json.dumps(cert, separators=(",", ":")) + "\n").encode("utf-8"))
        print(f"{n},{len(cert['steps'])},{length}")

if __name__ == "__main__":
    main()
