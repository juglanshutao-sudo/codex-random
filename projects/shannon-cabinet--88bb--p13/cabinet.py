"""Compare two Boolean formulas in a shared reduced ordered decision diagram."""
import argparse
import json
import os
import tempfile
from pathlib import Path

from expressions import NAME, compile_program, parse
from order_search import explore
from robdd import Manager

ROOTS = ("left", "right", "difference")


def parse_order(text):
    if isinstance(text, str):
        text = [s.strip() for s in text.split(",")] if text.strip() else []
    if not isinstance(text, list) or any(not isinstance(s, str) or not NAME.fullmatch(s) for s in text):
        raise ValueError("order must contain valid variable names")
    if len(text) != len(set(text)):
        raise ValueError("duplicate variable in order")
    return text


def build(formulas, order, node_limit):
    manager = Manager(order, node_limit)
    left, right = (compile_program(manager, program) for program in formulas)
    difference = manager.apply("^", left, right)
    roots = dict(zip(ROOTS, (left, right, difference)))
    witness = manager.witness(difference)
    report = {
        "order": list(order), "equivalent": left == right, "universe_size": 1 << len(order),
        "roots": roots, "satisfying": {name: manager.count(root) for name, root in roots.items()},
        "decision_nodes": {name: len(manager.reachable([root])) for name, root in roots.items()},
        "shared_decision_nodes": len(manager.reachable(roots.values())),
        "counterexample": witness,
        "at_counterexample": None if witness is None else {
            name: manager.evaluate(roots[name], witness) for name in ("left", "right")
        },
    }
    return manager, report


def dot(manager, roots):
    lines = ['digraph cabinet {', '  rankdir=TB;']
    reachable = manager.reachable(roots.values())
    for name, root in roots.items():
        lines.extend([f'  {name} [shape=plaintext];', f'  {name} -> n{root};'])
    terminals = {root for root in roots.values() if root < 2}
    for handle in sorted(reachable):
        level, low, high = manager.nodes[handle]
        lines.append(f'  n{handle} [label="{manager.order[level]}"];')
        for bit, child in enumerate((low, high)):
            if child < 2:
                terminals.add(child)
            style = "solid" if bit else "dashed"
            lines.append(f'  n{handle} -> n{child} [label="{bit}",style={style}];')
    for handle in sorted(terminals):
        lines.append(f'  n{handle} [label="{handle}",shape=box];')
    return "\n".join(lines + ["}", ""])


def export_graph(destination, graph, case_path):
    if case_path and destination.exists() and destination.samefile(case_path):
        raise ValueError("DOT destination and input case refer to the same file")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(graph)
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def text_report(reports):
    sections = []
    for report in reports:
        lines = ["EQUIVALENT" if report["equivalent"] else "DIFFERENT",
                 "Order  " + (", ".join(report["order"]) or "(no variables)"),
                 "Function      Root       True assignments       Decision nodes"]
        for name in ROOTS:
            value = report["satisfying"][name]
            lines.append(f'{name:<12} {report["roots"][name]:>5} {value:>15} / {report["universe_size"]:<7} {report["decision_nodes"][name]:>8}')
        lines.append(f'Shared decision nodes  {report["shared_decision_nodes"]}')
        if report["counterexample"] is not None:
            witness = ", ".join(f"{k}={v}" for k, v in report["counterexample"].items()) or "(empty assignment)"
            values = report["at_counterexample"]
            lines.extend([f'Counterexample  {witness}', f'Outputs         left={values["left"]}, right={values["right"]}'])
        sections.append("\n".join(lines))
    return "\n\n".join(sections)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formulas", nargs="*", metavar="FORMULA")
    parser.add_argument("--case", type=Path, help="JSON object containing left, right and optional order")
    parser.add_argument("--order", help="comma-separated full input universe; unused names are allowed")
    parser.add_argument("--alt-order", action="append", default=[], help="compare another permutation (repeatable)")
    parser.add_argument("--node-limit", type=int, default=100_000, help="maximum allocated decision nodes per manager")
    parser.add_argument("--search", type=int, metavar="TRIALS",
                        help="try orders to minimize the shared graph (including the starting order in the budget)")
    parser.add_argument("--json", action="store_true", help="write machine-readable results to stdout")
    parser.add_argument("--dot", type=Path, help="write the first order's shared graph in Graphviz DOT format")
    args = parser.parse_args(argv)
    try:
        case = {}
        if args.case:
            if args.formulas:
                raise ValueError("choose a case file or two formulas")
            case = json.loads(args.case.read_text(encoding="utf-8"))
            if not isinstance(case, dict) or not {"left", "right"} <= case.keys():
                raise ValueError("case requires left and right formula strings")
            source = [case["left"], case["right"]]
        else:
            if len(args.formulas) != 2:
                raise ValueError("supply two quoted formulas or --case FILE")
            source = args.formulas
        programs = []
        needed = set()
        for name, expression in zip(ROOTS, source):
            try:
                program, names = parse(expression)
            except ValueError as exc:
                raise ValueError(f"{name} formula: {exc}") from exc
            programs.append(program)
            needed.update(names)
        order = parse_order(args.order if args.order is not None else case.get("order", sorted(needed)))
        missing = needed.difference(order)
        if missing:
            raise ValueError("order omits variables: " + ", ".join(sorted(missing)))
        orders = [order] + [parse_order(s) for s in args.alt_order]
        if any(set(alt) != set(order) for alt in orders[1:]):
            raise ValueError("each alternate order must use the same variable universe")
        reports = []
        graph = None
        for this_order in orders:
            manager, report = build(programs, this_order, args.node_limit)
            if args.dot and not reports:
                graph = dot(manager, report["roots"])
            reports.append(report)
        payload = {"formulas": dict(zip(ROOTS, source)), "reports": reports}
        if args.search is not None:
            def score(candidate):
                _, candidate_report = build(programs, candidate, args.node_limit)
                return candidate_report["shared_decision_nodes"]
            search = explore(order, reports[0]["shared_decision_nodes"], score, args.search)
            payload["order_search"] = search
        if graph is not None:
            export_graph(args.dot, graph, args.case)
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(text_report(reports))
            if args.search is not None:
                print(f'\nOrder search     {search["attempted"]} tried; {search["limited"]} over limit; {search["stop"]}')
                print(f'Shared nodes     {search["initial_shared_nodes"]} → {search["best_shared_nodes"]}')
                print('Best order       ' + (', '.join(search["best_order"]) or '(no variables)'))
                print('Global minimum   ' + ('proven' if search["global_minimum_proven"] else 'unproven'))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"cabinet: {exc}\n")


if __name__ == "__main__":
    main()
