#!/usr/bin/env python3
"""Render or independently read back all saved print states."""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from src.press import press, verify


def main():
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="单块版四墨不可逆减版套印")
    parser.add_argument('action',choices=['render','verify'])
    parser.add_argument('--out', type=Path, default=base/'edition', help='edition directory')
    parser.add_argument('--inks', type=Path, default=base/'inks.json', help='paper and ink JSON')
    parser.add_argument('--scale', type=int, choices=[1,2,3,4], default=3, help='render at multiples of 960 × 600')
    args = parser.parse_args()
    try:
        if args.action=='render':
            report=press(args.out,args.scale,args.inks)
            (args.out/'measurements.json').write_text(json.dumps(report,indent=2)+'\n')
        else:
            report=verify(args.out,args.inks)
        print(json.dumps(report,ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as err:
        parser.exit(2,f"print: {err}\n")


if __name__ == '__main__':
    main()
