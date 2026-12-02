"""Convert one function from GCC's Graphviz dot_json CFG export to a named graph."""
import argparse
import json
import re
import sys
from pathlib import Path


def convert(dump, function):
    if not isinstance(dump, dict) or dump.get("directed") is not True:
        raise ValueError("expected directed Graphviz dot_json output")
    objects = dump.get("objects", [])
    cluster = next((o for o in objects if o.get("name") == "cluster_" + function), None)
    if cluster is None or "nodes" not in cluster:
        raise ValueError(f"no GCC function cluster named {function!r}")
    selected = set(cluster["nodes"])
    names = {}
    for obj in objects:
        if obj["_gvid"] not in selected:
            continue
        match = re.fullmatch(r"fn_[0-9]+_basic_block_([0-9]+)", obj["name"])
        if not match:
            raise ValueError("unrecognized basic block identifier in function cluster")
        label = obj.get("label")
        names[obj["_gvid"]] = label if label in ("ENTRY", "EXIT") else "bb" + match[1]
    if (set(names) != selected or len(set(names.values())) != len(names)
            or not {"ENTRY", "EXIT"}.issubset(names.values())):
        raise ValueError("incomplete or ambiguous GCC function nodes")
    successors = {n: set() for n in names.values()}
    for edge in dump.get("edges", []):
        tail, head = edge["tail"], edge["head"]
        if tail not in names and head not in names:
            continue
        if tail not in names or head not in names:
            raise ValueError("edge crosses function cluster")
        style = edge.get("style", "")
        if style == "invis" or (style == "dotted" and str(edge.get("weight")) == "0"):
            continue
        if style not in ("dotted,bold", "solid,bold"):
            raise ValueError(f"unsupported GCC edge style {style!r}")
        successors[names[tail]].add(names[head])
    if not successors["ENTRY"] or successors["EXIT"]:
        raise ValueError("missing entry edge or outgoing exit edge")
    return {"entry": "ENTRY", "blocks": {n: sorted(v) for n, v in sorted(successors.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", help="dot -Tdot_json output file, or - for stdin")
    parser.add_argument("function", help="function name as emitted by GCC")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.dump == "-" else Path(args.dump).read_text(encoding="utf-8")
        print(json.dumps(convert(json.loads(raw), args.function), indent=2))
    except (OSError, TypeError, KeyError, ValueError, AttributeError, RecursionError) as error:
        parser.exit(2, f"gcc-cfg: {error}\n")


if __name__ == "__main__":
    main()
