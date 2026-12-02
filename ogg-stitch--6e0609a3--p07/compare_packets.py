"""Compare logical Ogg packet payloads after repagination or serial renumbering."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from ogg_stitch import mapping
from stitch import Inspector


def fingerprints(data):
    report = Inspector().run(data, 1048576)
    if report["issues"]:
        first = report["issues"][0]
        raise ValueError(f"unverified container: {first['code']} at byte {first['offset']}")
    streams = {}
    for page in report["pages"]:
        streams.setdefault((page["chain"], page["serial"]), [])
    for packet in report["packets"]:
        digest = sha256()
        for span in packet["spans"]:
            digest.update(data[span["start"]:span["end"]])
        streams[packet["chain"], packet["serial"]].append((packet["bytes"], digest.hexdigest()))
    return list(streams.items())


def compare(left, right):
    original, candidate = fingerprints(left), fingerprints(right)
    first = None
    for i in range(max(len(original), len(candidate))):
        if i >= min(len(original), len(candidate)):
            first = {"stream": i, "reason": "stream_count"}
            break
        (left_chain, left_serial), a = original[i]
        (right_chain, right_serial), b = candidate[i]
        if left_chain != right_chain:
            first = {"stream": i, "reason": "chain_boundary"}
            break
        if a != b:
            k = next((j for j,(x,y) in enumerate(zip(a,b)) if x != y), min(len(a),len(b)))
            first = dict(stream=i, chain=left_chain, left_serial=left_serial, right_serial=right_serial,
                         packet=k, left=a[k] if k<len(a) else None, right=b[k] if k<len(b) else None)
            break
    return dict(equal=first is None, first_difference=first, streams=[len(original),len(candidate)],
                packet_counts=[sum(len(p) for _,p in side) for side in (original,candidate)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        with mapping(args.original) as original, mapping(args.candidate) as candidate:
            result = compare(original, candidate)
        print(json.dumps(result, indent=2))
        return int(not result["equal"])
    except (ValueError, OSError) as exc:
        parser.exit(2, f"comparison unavailable: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
