"""Run both original Unicode 16.0 test suites, including every direction bit."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from layout import EXAMPLES, UCD, arrange, engine

DATA = Path(__file__).resolve().parent / "data"
HASHES = {"BidiCharacterTest": "d04a51a90052dcd71c4e91ee5b3a9d973ee35c12406b5a99875ac8163c8f2804",
          "BidiTest": "93e5eb9d88ca89dcf895f5576486a3363762ad2aa8f2db2fa56fe60cb82b9520"}


def all_cases(name, raw):
    for line, value in enumerate(raw.decode("utf-8").splitlines(), 1):
        s = value.split("#", 1)[0].strip()
        if not s:
            continue
        if name == "BidiCharacterTest":
            seq, base, p, lev, order = s.split(";")
            yield line, "".join(chr(int(x, 16)) for x in seq.split()), ("ltr", "rtl", "auto")[int(base)], int(p), lev, order
        elif s.startswith("@Levels:"):
            lev = s.split(":", 1)[1].strip()
        elif s.startswith("@Reorder:"):
            order = s.split(":", 1)[1].strip()
        elif not s.startswith("@"):
            seq, mask = s.split(";")
            txt = "".join(EXAMPLES[x] for x in seq.split())
            for bit, base in [(1, "auto"), (2, "ltr"), (4, "rtl")]:
                if int(mask, 16) & bit:
                    yield line, txt, base, None, lev, order


def run(name, limit=None):
    raw = gzip.decompress((DATA / (name + ".txt.gz")).read_bytes())
    digest = hashlib.sha256(raw).hexdigest()
    if digest != HASHES[name] or f"# {name}-{UCD}.txt" != raw.splitlines()[0].decode():
        raise ValueError("official data version or SHA-256 mismatch: " + name)
    total = failed = 0
    first = []
    for line, txt, base, para, expected, order in all_cases(name, raw):
        if total == limit:
            break
        p, classes, raw_levels = engine().paragraph(txt, base)
        levels, visual = arrange(classes, raw_levels, p)
        actual = " ".join("x" if x is None else str(x) for x in levels)
        actual_order = " ".join(map(str, visual))
        if (para is not None and para != p) or expected != actual or order != actual_order:
            failed += 1
            if len(first) < 5:
                first.append(dict(line=line, base=base, paragraph=[para,p],
                                  levels=[expected, actual], visual=[order, actual_order]))
        total += 1
    return dict(file=name + ".txt", sha256=digest, directions_tested=total, failed=failed, first_failures=first)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="first 500 direction cases per suite")
    args = parser.parse_args()
    suites = [run(n, 500 if args.quick else None) for n in HASHES]
    print(json.dumps(dict(unicode=UCD, engine=engine().version, suites=suites), indent=2))
    raise SystemExit(any(s["failed"] for s in suites))
