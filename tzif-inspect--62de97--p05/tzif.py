"""Inspect explicit transitions stored in a TZif file (Python 3.10+)."""
import argparse
import hashlib
import json
import struct
import sys
from datetime import datetime, timedelta, timezone

LIMIT = 16 * 1024 * 1024
EPOCH = datetime(1970, 1, 1)


class Invalid(ValueError):
    pass


class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def take(self, n):
        start = self.pos
        if n > len(self.data) - start:
            raise Invalid(f"truncated field at byte {start} (needs {n} bytes)")
        self.pos += n
        return self.data[start:self.pos]

    def block(self, width):
        start = self.pos
        if self.take(4) != b"TZif":
            raise Invalid(f"missing TZif signature at byte {start}")
        version_byte = self.take(1)
        if version_byte not in (b"\0", b"2", b"3", b"4"):
            raise Invalid(f"unknown TZif version at byte {start + 4}")
        self.take(15)
        ut, std, leaps, times, kinds, chars = struct.unpack(">6I", self.take(24))
        if not 1 <= kinds <= 256 or not chars or ut not in (0, kinds) or std not in (0, kinds):
            raise Invalid(f"inconsistent counts at byte {start+20}")
        size = (width+1)*times + 6*kinds + chars + (width+4)*leaps + std + ut
        if size > len(self.data) - self.pos:
            raise Invalid(f"truncated block at byte {start}: declares {size} data bytes")
        fmt = ">q" if width == 8 else ">i"
        stamps = [row[0] for row in struct.iter_unpack(fmt, self.take(width*times))]
        if any(x >= y for x,y in zip(stamps, stamps[1:])):
            raise Invalid("timestamps must strictly increase")
        indices = self.take(times)
        raw_types = list(struct.iter_unpack(">iBB", self.take(kinds*6)))
        names = self.take(chars)
        if names[-1] != 0 or any(i >= kinds for i in indices):
            raise Invalid("unterminated designation table or invalid transition type index")
        types = []
        for offset, daylight, name_idx in raw_types:
            if name_idx >= chars or daylight > 1 or offset == -2147483648:
                raise Invalid("invalid local time type")
            name = names[name_idx:names.index(0, name_idx)]
            if any(not 32 <= x < 127 for x in name):
                raise Invalid("non-printable local time designation")
            types.append(dict(offset=offset, dst=bool(daylight), name=name.decode("ascii")))
        # Leap-aware clocks are explicitly excluded from the wall-time audit.
        self.take((width+4)*leaps)
        std_flags, ut_flags = self.take(std), self.take(ut)
        if any(i > 1 for i in std_flags+ut_flags):
            raise Invalid("invalid time indicator flag")
        if any(flag and not (std_flags and std_flags[i]) for i,flag in enumerate(ut_flags)):
            raise Invalid("UT indicator requires a standard-time indicator")
        return dict(version=1 if version_byte == b"\0" else int(version_byte),
                    stamps=stamps, indices=indices, types=types, leap_count=leaps)


def parse(data):
    r = Reader(data)
    table = r.block(4)
    footer = None
    if table["version"] != 1:
        version = table["version"]
        table = r.block(8)
        if table["version"] != version:
            raise Invalid("TZif block versions disagree")
        tail = r.take(len(data)-r.pos)
        if len(tail) < 2 or tail[:1] != b"\n" or tail[-1:] != b"\n" or any(not 32 <= c < 127 for c in tail[1:-1]):
            raise Invalid("invalid footer framing or character")
        footer = tail[1:-1].decode("ascii")
    if r.pos != len(data):
        raise Invalid("unexpected data after v1 block")
    if table["leap_count"]:
        raise Invalid("leap-aware TZif clock is outside the POSIX transition audit")
    return table, footer


def clock(seconds):
    try:
        return (EPOCH+timedelta(seconds=seconds)).isoformat()
    except OverflowError:
        return None


def describe(table, low=None, high=None):
    previous = 0
    for stamp, index in zip(table["stamps"], table["indices"]):
        before, after = table["types"][previous], table["types"][index]
        previous = index
        if (low is not None and stamp < low) or (high is not None and stamp >= high):
            continue
        delta = after["offset"]-before["offset"]
        yield dict(epoch=stamp, utc=clock(stamp), before=before, after=after,
                   last_local=clock(stamp-1+before["offset"]), first_local=clock(stamp+after["offset"]),
                   change_seconds=delta, kind="gap" if delta>0 else "fold" if delta<0 else "same-clock")


def bound(text):
    try:
        return int(text)
    except ValueError:
        pass
    try:
        dt = datetime.fromisoformat(text.removesuffix("Z") + ("+00:00" if text.endswith("Z") else ""))
        if dt.tzinfo is None or dt.microsecond:
            raise ValueError
        delta = dt.astimezone(timezone.utc).replace(tzinfo=None)-EPOCH
        return delta.days*86400 + delta.seconds
    except (ValueError,OverflowError):
        raise argparse.ArgumentTypeError("use signed epoch seconds or ISO time with zone and integral seconds")


def load(path):
    with open(path, "rb") as f:
        data = f.read(LIMIT+1)
    if len(data) > LIMIT:
        raise Invalid("file exceeds the 16 MiB input limit")
    table, footer = parse(data)
    return table, footer, hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="compiled zoneinfo file")
    parser.add_argument("--from", dest="low", type=bound, help="inclusive epoch or offset-aware ISO time")
    parser.add_argument("--until", dest="high", type=bound, help="exclusive epoch or offset-aware ISO time")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.low is not None and args.high is not None and args.low >= args.high:
        parser.error("start must precede end")
    try:
        table, footer, digest = load(args.file)
    except (OSError, Invalid) as exc:
        parser.exit(2, f"tzif: {exc}\n")
    rows = list(describe(table,args.low,args.high))
    metadata = dict(sha256=digest, version=table["version"], footer=footer,
                    explicit_count=len(table["stamps"]), initial_type=table["types"][0],
                    explicit_first=next(iter(table["stamps"]),None),
                    explicit_last=table["stamps"][-1] if table["stamps"] else None,
                    selection=dict(from_inclusive=args.low,until_exclusive=args.high))
    if args.json:
        print(json.dumps({**metadata,"transitions":rows},indent=2))
    else:
        print(f"TZif v{metadata['version']} | {digest}")
        print(f"Explicit transitions: {len(rows)} selected of {metadata['explicit_count']}; initial type: {table['types'][0]}")
        print(f"Footer (unexpanded): {footer!r}")
        for row in rows:
            print(f"{row['utc'] or row['epoch']} UTC  {row['kind']:10} {row['change_seconds']:+7d}s  "
                  f"{row['last_local']} {row['before']['name']} -> {row['first_local']} {row['after']['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
