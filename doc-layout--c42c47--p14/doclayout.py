"""Command line interface. All exports go to stdout."""
import argparse
import json
import sys
from pathlib import Path

from layout import LayoutPlan, parse, render


def widths(value):
    result = set()
    try:
        for part in value.split(","):
            bounds = [int(x) for x in part.split("..")]
            if len(bounds) not in (1, 2) or not 1 <= bounds[0] <= bounds[-1] <= 10000:
                raise ValueError
            result.update(range(bounds[0], bounds[-1] + 1))
        if not result or len(result) > 200:
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError("use widths 1..10000, at most 200; e.g. 8,12,15..20")
    return sorted(result)


def state(g):
    return g["mode"] + ("*" if g["inherited"] else "")


def transitions(results):
    previous = {}
    changes = []
    for result in results:
        for g in result["groups"]:
            current = state(g)
            label = g["source"]
            prior = previous.get(label)
            width = result["width"]
            if prior is None or prior[1] != current:
                old_width, old_mode, old_witness = prior or (None, None, None)
                interval = ("initial" if prior is None else
                            "adjacent" if width == old_width + 1 else "sampled")
                changes.append(dict(width=width, source=label, before=old_mode, after=current,
                                    witness=g["witness"], previous_width=old_width,
                                    previous_witness=old_witness, interval=interval))
            previous[label] = (width, current, g["witness"])
    return changes


def explain(witness):
    if witness is None:
        return "inherited from flat parent"
    result = witness["reason"]
    if "scope" in witness:
        result += " / " + witness["scope"]
    if "source" in witness:
        result += " / " + witness["source"]
    result += f' @ column {witness["column"]}'
    if "token_offset" in witness:
        result += f' (offset {witness["token_offset"]})'
    return result


def write_report(results, group, mode):
    changes = transitions(results)
    if group and all(g["source"] != group for g in results[0]["groups"]):
        raise ValueError(f"group not found: {group}")
    if group:
        changes = [c for c in changes if c["source"] == group]
        for r in results:
            r["groups"] = [g for g in r["groups"] if g["source"] == group]
    if mode == "json":
        report = dict(schema="doc-layout/1", results=results, changes=changes)
        print(json.dumps(report, indent=2, ensure_ascii=True))
        return
    if mode == "text":
        sys.stdout.write(results[0]["text"])
        return
    if mode == "trace":
        for r in results:
            print(f'WIDTH {r["width"]}')
            for i, line in enumerate(r["text"].split("\n"), 1):
                print(f"{i:>3} |{line}")
            for g in r["groups"]:
                print(f'  {g["source"]}  {state(g)}  L{g["line"]}:C{g["column"]}'
                      f'  free={g["remaining"]}  {explain(g["witness"])}')
            for s in r["overflows"]:
                qualifier = " intrinsically too wide" if s["intrinsic"] else ""
                print(f'  OVERFLOW {s["source"]}  {s["kind"]}{qualifier}'
                      f'  L{s["line"]}:C{s["first_over"]}..{s["end_column"]}')
            print()
    print("SAMPLED WIDTHS  GROUP  MODE  |  FIRST-LINE EVIDENCE")
    if not changes:
        print("(no groups)")
    for c in changes:
        current_width = c["width"]
        if c["interval"] == "initial":
            print(f'{current_width}  {c["source"]}  {c["after"]}  [initial]')
        else:
            old = c["previous_width"]
            qualifier = "adjacent" if c["interval"] == "adjacent" else "sampled interval"
            print(f'{old} -> {current_width}  {c["source"]}  {c["before"]} -> {c["after"]}'
                  f'  [{qualifier}]')
            print(f'  {old:>4} | {explain(c["previous_witness"])}')
        print(f'  {current_width:>4} | {explain(c["witness"])}')


def main():
    ap = argparse.ArgumentParser(description="Compare widths and inspect labelled group decisions.")
    ap.add_argument("file", help="JSON document, or '-' for stdin")
    ap.add_argument("-w", "--widths", type=widths, default=[20], help="e.g. 12,16,20..24")
    ap.add_argument("-f", "--format", choices=("trace", "text", "table", "json"), default="trace")
    ap.add_argument("-g", "--group", help="show decisions for this source ID")
    args = ap.parse_args()
    if args.format == "text" and len(args.widths) != 1:
        ap.error("text output requires exactly one width")
    try:
        data = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        doc = LayoutPlan(parse(json.loads(data)))
        write_report([render(doc, w) for w in args.widths], args.group, args.format)
    except (OSError, ValueError, RecursionError) as err:
        ap.exit(2, f"doclayout: {err}\n")


if __name__ == "__main__":
    main()
