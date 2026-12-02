"""Constructive usefulness for well-typed, finite constructor patterns."""
import argparse
import json
from pathlib import Path
import sys

from matchspec import (
    ANY, InputError, Term, Undecided, external, first_match, load_spec, matches,
    parse_term, read_json, variants,
)


class Search:
    def __init__(self, types, budget, trace_limit):
        self.types = types
        self.budget = budget
        self.steps = 0
        self.trace_limit = trace_limit
        self.trace = []
        self.trace_count = 0
        self.phase = ""

    def spend(self):
        if self.steps >= self.budget:
            raise Undecided(f"work budget {self.budget} reached during {self.phase}")
        self.steps += 1

    def record(self, depth, action, rows, columns, **detail):
        self.trace_count += 1
        if len(self.trace) < self.trace_limit:
            self.trace.append(dict(phase=self.phase, depth=depth, action=action,
                                   rows=rows, columns=columns, **detail))

    def ground(self, pattern, ref):
        self.spend()
        constructors = variants(self.types, ref)
        tag = next(iter(constructors)) if pattern == ANY else pattern.tag
        fields = constructors[tag]
        parts = (ANY,) * len(fields) if pattern == ANY else pattern.children
        return Term(tag, tuple(self.ground(p, t) for p, t in zip(parts, fields)))

    def useful(self, matrix, candidate, refs, depth=0):
        self.spend()
        if not candidate:
            self.record(depth, "covered" if matrix else "open", len(matrix), 0)
            return None if matrix else ()
        pattern, tail = candidate[0], candidate[1:]
        constructors = variants(self.types, refs[0])
        if pattern == ANY:
            present = {row[0].tag for row in matrix}
            missing = next((tag for tag in constructors if tag not in present), None)
            if missing is not None:
                default = [row[1:] for row in matrix if row[0] == ANY]
                self.record(depth, "default", len(matrix), len(refs), tag=missing,
                            retained=len(default))
                rest = self.useful(default, tail, refs[1:], depth + 1)
                if rest is None:
                    return None
                fields = constructors[missing]
                head = self.ground(Term(missing, (ANY,) * len(fields)), refs[0])
                return (head,) + rest
            choices = constructors
        else:
            choices = (pattern.tag,)

        for tag in choices:
            fields = constructors[tag]
            wilds = (ANY,) * len(fields)
            specialized = []
            for row in matrix:
                if row[0] == ANY:
                    specialized.append(wilds + row[1:])
                elif row[0].tag == tag:
                    specialized.append(row[0].children + row[1:])
            self.record(depth, "specialize", len(matrix), len(refs), tag=tag,
                        retained=len(specialized))
            parts = wilds if pattern == ANY else pattern.children
            found = self.useful(specialized, parts + tail, fields + refs[1:], depth + 1)
            if found is not None:
                return (Term(tag, found[:len(fields)]),) + found[len(fields):]
        return None

    def intersection(self, left, right):
        """Return their joint pattern, leaving concrete instantiation to ground()."""
        self.spend()
        if left == ANY:
            return right
        if right == ANY:
            return left
        if left.tag != right.tag:
            return None
        children = []
        for a, b in zip(left.children, right.children):
            child = self.intersection(a, b)
            if child is None:
                return None
            children.append(child)
        return Term(left.tag, tuple(children))


def explain_replay(spec, value):
    """Show the first constructor disagreement in each arm at a JSON array path."""
    def mismatch(pattern, concrete, path):
        if pattern == ANY:
            return None
        if pattern.tag != concrete.tag:
            return dict(path=path, expected=pattern.tag, actual=concrete.tag)
        for index, (child, given) in enumerate(zip(pattern.children, concrete.children), 1):
            problem = mismatch(child, given, path + [index])
            if problem is not None:
                return problem
        return None

    result = []
    for i, (label, pattern) in enumerate(spec.arms, 1):
        difference = mismatch(pattern, value, [])
        result.append(dict(arm=i, label=label, matches=difference is None, mismatch=difference))
    return result


def analyze(spec, budget=100000, trace_limit=0):
    machine = Search(spec.types, budget, trace_limit)
    rows, matrix = [], []
    try:
        for i, (label, pattern) in enumerate(spec.arms, 1):
            machine.phase = f"arm {i}"
            fresh = machine.useful(matrix, (pattern,), (spec.subject,))
            new = fresh[0] if fresh is not None else None
            shared = owner = None
            for prior, in matrix:
                joint = machine.intersection(prior, pattern)
                if joint is not None:
                    shared = machine.ground(joint, spec.subject)
                    owner = first_match(spec.arms, shared)
                    if owner is None or owner >= i or not matches(pattern, shared):
                        raise AssertionError("overlap witness failed replay")
                    break
            if new is not None and first_match(spec.arms, new) != i:
                raise AssertionError("new witness failed replay")
            status = "redundant" if new is None else "partial" if shared is not None else "fresh"
            rows.append(dict(arm=i, label=label, status=status,
                             new_witness=external(new) if new is not None else None,
                             overlap_witness=external(shared) if shared is not None else None,
                             overlap_first_arm=owner))
            matrix.append((pattern,))
        machine.phase = "exhaustiveness"
        gap = machine.useful(matrix, (ANY,), (spec.subject,))
        if gap is not None and first_match(spec.arms, gap[0]) is not None:
            raise AssertionError("missing witness failed replay")
        result = dict(status="exhaustive" if gap is None else "incomplete",
                      missing_witness=None if gap is None else external(gap[0]))
    except (Undecided, RecursionError) as exc:
        result = dict(status="undecided", reason=str(exc) if isinstance(exc, Undecided)
                      else f"Python recursion limit reached during {machine.phase}")
    result.update(rows=rows, work=machine.steps)
    if trace_limit:
        result.update(trace=machine.trace, omitted_events=machine.trace_count - len(machine.trace))
    return result


def cover_certificate(spec, arm, budget):
    """Extract a deletion-minimal cover and an essential value for each member."""
    if not 1 <= arm <= len(spec.arms):
        raise InputError(f"arm must be in 1..{len(spec.arms)}")
    machine = Search(spec.types, budget, 0)
    target = spec.arms[arm - 1][1]

    def gap(indices, query):
        return machine.useful([(spec.arms[i - 1][1],) for i in indices], (query,), (spec.subject,))

    try:
        core = list(range(1, arm))
        machine.phase = f"reachability of arm {arm}"
        fresh = gap(core, target)
        if fresh is not None:
            assert first_match(spec.arms, fresh[0]) == arm
            return dict(status="reachable", arm=arm, new_witness=external(fresh[0]), work=machine.steps)
        # Prefer keeping earlier rows when equivalent choices are possible.
        for i in reversed(range(1, arm)):
            machine.phase = f"trying deletion of arm {i}"
            remaining = [k for k in core if k != i]
            if gap(remaining, target) is None:
                core = remaining

        members = []
        for i in core:
            machine.phase = f"isolating arm {i}"
            remaining = [k for k in core if k != i]
            # The full core covers the candidate, so any gap after dropping i
            # belongs to i. Replaying here also records its owner in original order.
            value = gap(remaining, target)[0]
            assert matches(spec.arms[i - 1][1], value) and matches(target, value)
            assert not any(matches(spec.arms[k - 1][1], value) for k in remaining)
            members.append(dict(arm=i, label=spec.arms[i - 1][0], private_witness=external(value),
                                original_first_arm=first_match(spec.arms, value)))
        return dict(status="covered", arm=arm, members=members, work=machine.steps)
    except (Undecided, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, Undecided) else f"Python recursion limit during {machine.phase}"
        return dict(status="undecided", arm=arm, reason=reason, work=machine.steps)


def render(result):
    def display(term):
        return json.dumps(term, ensure_ascii=False, separators=(",", ":"))
    lines = []
    for row in result.get("rows", []):
        lines.append(f'{row["arm"]:>3}  {row["status"]:<9} {row["label"]}')
        if row["new_witness"] is not None:
            lines.append(f'     newly reaches this arm  {display(row["new_witness"])}')
        if row["overlap_first_arm"] is not None:
            lines.append(f'     already hits arm {row["overlap_first_arm"]}  {display(row["overlap_witness"])}')
    lines.append(result["status"].upper())
    if result.get("missing_witness") is not None:
        lines.append(f'  missing  {display(result["missing_witness"])}')
    if "reason" in result:
        lines.append("  " + result["reason"])
    for item in result.get("trace", []):
        lines.append(f'  {item["phase"]:<14} {item["depth"]:>3}  {item["action"]:<10} '
                     f'{item["rows"]}x{item["columns"]}  {item.get("tag", "")}')
    if result.get("omitted_events"):
        lines.append(f'  {result["omitted_events"]} more trace events')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="analyze the arms in first-match order")
    check.add_argument("--budget", type=int, default=100000)
    check.add_argument("--trace", type=int, metavar="EVENTS", default=0)
    check.add_argument("--json", action="store_true")
    replay = sub.add_parser("replay", help="interpret a concrete JSON value")
    cover = sub.add_parser("cover", help="explain coverage of one arm with a deletion-minimal core")
    cover.add_argument("--budget", type=int, default=100000)
    for p in (check, replay, cover):
        p.add_argument("file", type=Path)
    cover.add_argument("arm", type=int, help="one-based target arm")
    replay.add_argument("value", help="a JSON constructor value")
    replay.add_argument("--explain", action="store_true", help="show each match or its first disagreement")
    args = parser.parse_args()
    try:
        with args.file.open("rb") as stream:
            raw = stream.read(1048577)
        if len(raw) > 1048576:
            raise InputError("document exceeds the 1 MiB input limit")
        spec = load_spec(read_json(raw.decode("utf-8")))
        if args.command == "replay":
            value = parse_term(read_json(args.value), spec.subject, spec.types, "value", ground=True)
            idx = first_match(spec.arms, value)
            result = dict(value=external(value), first_arm=idx, label=spec.arms[idx-1][0] if idx else None)
            if args.explain:
                result["rows"] = explain_replay(spec, value)
        elif args.command == "cover":
            if args.budget < 1:
                raise InputError("--budget must be positive")
            result = cover_certificate(spec, args.arm, args.budget)
        else:
            if args.trace < 0 or args.budget < 1:
                raise InputError("--budget must be positive and --trace must be nonnegative")
            result = analyze(spec, args.budget, args.trace)
        if args.command == "check" and not args.json:
            print(render(result))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 3 if result.get("status") == "undecided" else 0
    except (ValueError, OSError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    except RecursionError:
        print('{"status":"undecided","reason":"Python recursion limit reached"}')
        return 3


if __name__ == "__main__":
    sys.exit(main())
