"""Locate source-level changes when moving between both pixel sampling policies."""
import argparse
import json
import zipfile
import zlib
from collections import Counter
from pathlib import Path
from geometry import membership_runs, row_spans
from roi_reader import read_regions


def compare(path, width, height):
    if width < 1 or height < 1 or width*height > 200_000_000:
        raise ValueError("invalid canvas dimensions")
    result = []
    for ordinal, region in enumerate(read_regions(path), 1):
        count = Counter()
        first = {}
        if region.kind != "rectangle":
            for y in range(max(0,region.bounds[1]), min(height,region.bounds[3])):
                tagged = [(i, lo, hi) for i, rule in enumerate(("center","imagej"), 1)
                          for lo, hi in row_spans(region.points, y, width, rule)]
                for lo, hi, members in membership_runs(tagged, width):
                    if len(members) == 1 and lo != hi:
                        key = "center_only" if members == (1,) else "imagej_only"
                        count[key] += hi-lo
                        first.setdefault(key, [lo,y])
        result.append(dict(source_id=ordinal, member=region.member, center_only=count["center_only"],
                           imagej_only=count["imagej_only"], first_witness=first))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("width", type=int)
    parser.add_argument("height", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.input, args.width, args.height), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, KeyError, IndexError) as exc:
        parser.error(str(exc))
