"""Audit every phase against the source, then inspect a deletion frame."""
import argparse
import hashlib
import json
from pathlib import Path

from thinwitness import candidates, decode, digest, metrics, runs, source_bytes


def require_equal(actual, expected, where):
    # JSON booleans compare equal to integers in Python. Preserve their JSON types.
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(f"witness mismatch at {where}")


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate witness field {key}")
        obj[key] = value
    return obj


def draw(image, removed):
    fresh = set(removed)
    return "\n".join("".join("x" if i in fresh else "#" if image.pixels[i] else "."
                             for i in row) for row in image.rows())


def audit(source, bundle, frame=None):
    data = source_bytes(source)
    image = decode(data)
    with (bundle/"witness.json").open(encoding="utf-8") as stream:
        report = json.load(stream, object_pairs_hook=unique_pairs)
    if not isinstance(report,dict):
        raise ValueError("expected a witness object")
    initial = metrics(image)
    header = dict(schema=2, size=[image.w,image.h], before=initial,
                  adjacency=dict(foreground=8,background=4,exterior="white"),
                  algorithm="Guo-Hall, clockwise N-first, west guard first",
                  source_file_sha256=hashlib.sha256(data).hexdigest(), input_p4_sha256=digest(image))
    for key,val in header.items():
        require_equal(report.get(key),val,key)
    steps = report.get("steps")
    if not isinstance(steps,list) or not steps or len(steps)%2 or len(steps)>2*(initial["pixels"]+1):
        raise ValueError("invalid witness phase count")
    current = initial
    picture = None
    for seq, recorded in enumerate(steps):
        iteration, phase = seq//2+1, seq%2
        if phase == 0:
            in_round = 0
        remove = candidates(image,phase)
        if (iteration,phase) == frame:
            picture = draw(image,remove)
        for i in remove:
            image.pixels[i] = 0
        if remove:
            current = metrics(image)
            if (current["components"],current["holes"]) != (initial["components"],initial["holes"]):
                raise ValueError(f"topology changed in round {iteration} phase {phase}")
        expected = dict(round=iteration, phase=phase, removed=len(remove),
                        runs=runs(image,remove), after=current)
        require_equal(recorded,expected,f"round {iteration} phase {phase}")
        in_round += len(remove)
        if phase == 1 and (in_round == 0) != (seq == len(steps)-1):
            raise ValueError("witness must end at the first unchanged round")
    require_equal(report.get("after"),current,"after")
    require_equal(report.get("output_p4_sha256"),digest(image),"output_p4_sha256")
    # Read and check the delivered file, including its precise canonical encoding.
    stored = source_bytes(bundle/"skeleton.pbm")
    if stored != image.pbm() or decode(stored).pixels != image.pixels:
        raise ValueError("saved skeleton differs from replay")
    if frame is not None and picture is None:
        raise ValueError(f"frame out of range; rounds are 1..{len(steps)//2}, phases 0 and 1")
    return report, picture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("bundle",type=Path)
    parser.add_argument("--frame",nargs=2,type=int,metavar=("ROUND","PHASE"))
    args = parser.parse_args()
    try:
        report, picture = audit(args.input,args.bundle,tuple(args.frame) if args.frame else None)
    except (OSError, ValueError, RecursionError) as err:
        parser.exit(2,f"replay: {err}\n")
    print(f"Verified {len(report['steps'])} phases and the saved skeleton.")
    if picture is not None:
        print("x removed this phase    # retained    . background")
        print(picture)


if __name__ == "__main__":
    main()
