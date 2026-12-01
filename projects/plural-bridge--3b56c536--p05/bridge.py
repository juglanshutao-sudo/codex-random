#!/usr/bin/env python3
"""Create a proposed catalog and reviewer worksheet in a new directory."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

from catalog import migrate
from rules import Diagnostic
from triage import worksheet


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="old UTF-8 gettext PO")
    parser.add_argument("--rule", required=True, help="new declaration, e.g. 'nplurals=2; plural=(n != 1);'")
    parser.add_argument("--out", required=True, type=Path, help="new result directory")
    args = parser.parse_args(argv)
    stage = None
    try:
        if args.out.exists() or args.out.is_symlink():
            raise Diagnostic(f"output already exists: {args.out}")
        candidate, report = migrate(args.catalog.read_bytes(), args.rule)
        stage = Path(tempfile.mkdtemp(prefix='.plural-bridge-', dir=args.out.parent))
        (stage / 'candidate.po').write_bytes(candidate)
        (stage / 'review.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        (stage / 'triage.txt').write_text(worksheet(report), encoding='utf-8')
        stage.rename(args.out)
        stage = None
    except (ValueError, OSError) as exc:
        print(f"plural-bridge: {exc}", file=sys.stderr)
        return 2
    finally:
        if stage is not None:
            shutil.rmtree(stage, ignore_errors=True)
    entries = report['entries']
    fuzzy = sum(e['candidate_fuzzy'] for e in entries)
    print(f"{len(entries)} plural entries, {fuzzy} fuzzy. Review {args.out / 'triage.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
