"""Line Foundry. Monospaced quarter-cell paragraph composition."""
import argparse
from bisect import bisect_left
from dataclasses import asdict, dataclass
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

SOFT = "\u00ad"
NBSP = "\u00a0"


@dataclass(frozen=True)
class Policy:
    width: int
    hyphen: int = 45
    consecutive: int = 160
    fitness_jump: int = 70

    def __post_init__(self):
        for name, value in asdict(self).items():
            if type(value) is not int or value < int(name == "width"):
                raise ValueError(f"{name} requires an integer >= {int(name == 'width')}")


@dataclass(frozen=True)
class Break:
    ink_end: int
    after: int
    kind: str


@dataclass(frozen=True)
class Fit:
    natural: int
    spaces: int
    adjustment: int
    margin: int
    cubic: int
    fitness: int
    ragged: int


@dataclass
class Node:
    total: int
    previous: object
    index: int
    fit: object
    charges: dict


def validate(text):
    for i, ch in enumerate(text):
        if ch == "\r" and text[i + 1:i + 2] == "\n":
            continue
        if ch == SOFT:
            if 0 < i < len(text) - 1 and all(
                    "!" <= c <= "~" for c in (text[i - 1], text[i + 1])):
                continue
            raise ValueError(f"offset {i}: soft hyphen requires printable ASCII ink on both sides")
        if not (" " <= ch <= "~" or ch in (NBSP, "\n")):
            raise ValueError(f"offset {i}: unsupported character U+{ord(ch):04X}")


def segments(text):
    start = 0
    for match in re.finditer(r"\r\n|\n", text):
        yield start, text[start:match.start()], match.group()
        start = match.end()
    if start < len(text):
        yield start, text[start:], ""


class Paragraph:
    def __init__(self, raw, offset, ending, policy):
        self.raw, self.offset, self.ending, self.policy = raw, offset, ending, policy
        self.breaks = [Break(0, 0, "start")]
        self.glue = []
        for match in re.finditer(r" +|\u00ad", raw):
            a, b = match.span()
            if match.group() == SOFT:
                self.breaks.append(Break(a, b, "soft"))
            elif a and b < len(raw):
                self.glue.extend(range(a, b))
                if NBSP not in (raw[a-1], raw[b]):
                    self.breaks.append(Break(a, b, "space"))
        self.breaks.append(Break(len(raw), len(raw), "hard" if ending else "end"))
        self.advance = [0]
        for ch in raw:
            self.advance.append(self.advance[-1] + (0 if ch == SOFT else 4))

    def measures(self, start, end):
        left, right = self.breaks[start].after, self.breaks[end]
        gaps = bisect_left(self.glue, right.ink_end) - bisect_left(self.glue, left)
        base = self.advance[right.ink_end] - self.advance[left]
        return base, gaps

    def options(self, start):
        target = 4 * self.policy.width
        for end in range(start + 1, len(self.breaks)):
            point = self.breaks[end]
            base, gaps = self.measures(start, end)
            if base - 2 * gaps > target:
                break
            natural = base + 4 * (point.kind == "soft")
            delta = target - natural
            if delta < -2 * gaps:
                continue
            terminal = point.kind in ("end", "hard")
            capacity = (2 if delta < 0 else 4) * gaps
            move = delta if delta < 0 else (0 if terminal else min(delta, capacity))
            margin = delta - move
            # Round 80 * (abs(move)/capacity)^3 to nearest integer, ties up.
            cubic = (160 * abs(move)**3 + capacity**3) // (2 * capacity**3) if move else 0
            if margin and not terminal:
                fitness = 3
            elif 2 * move < -capacity:
                fitness = 0
            elif 2 * move > capacity:
                fitness = 2
            else:
                fitness = 1
            yield end, Fit(natural, gaps, move, margin, cubic, fitness,
                           0 if terminal else 3 * margin**2)

    def extend(self, node, end, fit):
        kind = self.breaks[end].kind
        previous_kind = self.breaks[node.index].kind
        adjacent = node.fit and abs(node.fit.fitness - fit.fitness) > 1
        charges = {"line": 10, "spacing": fit.cubic, "ragged": fit.ragged,
                   "hyphen": self.policy.hyphen if kind == "soft" else 0,
                   "consecutive_hyphens": self.policy.consecutive if kind == previous_kind == "soft" else 0,
                   "fitness_jump": self.policy.fitness_jump if adjacent and kind not in ("end", "hard") else 0}
        return Node(node.total + sum(charges.values()), node, end, fit, charges)

    def failure(self, index):
        a, b = self.breaks[index:index+2]
        base, gaps = self.measures(index, index + 1)
        return {"status": "infeasible", "furthest_reachable_offset": self.offset + a.after,
                "next_break_offset": self.offset + b.after,
                "next_span": self.raw[a.after:b.after], "next_break_kind": b.kind,
                "minimum_next_line_quarters": base - 2 * gaps + 4 * (b.kind == "soft"),
                "target_quarters": self.policy.width * 4}

    def solve(self, greedy):
        root = Node(0, None, 0, None, {})
        if greedy:
            node = root
            while node.index != len(self.breaks) - 1:
                choice = None
                for choice in self.options(node.index):
                    pass
                if choice is None:
                    return self.failure(node.index)
                node = self.extend(node, *choice)
            return self.witness(node)

        finalists, furthest = self.optimal_candidates(track_counts=False)
        if not finalists:
            return self.failure(furthest)
        return self.witness(min(finalists.values(), key=lambda n: n.total))

    def optimal_candidates(self, track_counts):
        states = [{} for _ in self.breaks]
        states[0][(None, 0)] = Node(0, None, 0, None, {})
        furthest = 0
        for start, records in enumerate(states[:-1]):
            if not records:
                continue
            furthest = start
            for end, fit in self.options(start):
                # The endpoint already determines the previous hyphen flag.
                for (_, count), node in records.items():
                    key = (fit.fitness, count + 1 if track_counts else 0)
                    candidate = self.extend(node, end, fit)
                    best = states[end].get(key)
                    if best is None or candidate.total < best.total:
                        states[end][key] = candidate
        return states[-1], furthest

    def witness(self, node):
        total = node.total
        lines = []
        while node.previous is not None:
            point = self.breaks[node.index]
            left = self.breaks[node.previous.index].after
            ending = self.ending if point.kind == "hard" else ""
            fit = node.fit
            raw = self.raw[left:point.after] + ending
            preview = self.raw[left:point.ink_end].replace(SOFT, "")
            if point.kind == "soft":
                preview += "-"
            lo, hi = bisect_left(self.glue, left), bisect_left(self.glue, point.ink_end)
            gap_offsets = [self.offset + i for i in self.glue[lo:hi]]
            gap_width = 4 + Fraction(fit.adjustment, fit.spaces) if fit.spaces else None
            lines.append({"span": [self.offset + left, self.offset + left + len(raw)],
                          "source": raw, "preview": preview, "break": point.kind,
                          "natural_quarters": fit.natural, "adjustment_quarters": fit.adjustment,
                          "glue_offsets": gap_offsets, "each_glue_quarters": str(gap_width) if gap_width is not None else None,
                          "right_margin_quarters": fit.margin, "fitness": fit.fitness,
                          "charges": node.charges, "line_cost": sum(node.charges.values())})
            node = node.previous
        return {"status": "ok", "total_cost": total, "lines": lines[::-1]}


@dataclass
class Allocation:
    total: int
    previous: object
    paragraph: object
    last_line: object


def count_layouts(paragraphs, requested):
    # Each mandatory break resets fitness and the previous-hyphen flag. Only
    # total line count couples one hard segment to the following segment.
    allocations = {0: Allocation(0, None, None, None)}
    for paragraph in paragraphs:
        endpoints, _ = paragraph.optimal_candidates(track_counts=True)
        by_count = {}
        for (_, count), endpoint in endpoints.items():
            if count not in by_count or endpoint.total < by_count[count].total:
                by_count[count] = endpoint
        next_allocations = {}
        for before, prefix in allocations.items():
            for local_count, endpoint in by_count.items():
                count = before + local_count
                cost = prefix.total + endpoint.total
                if count not in next_allocations or cost < next_allocations[count].total:
                    next_allocations[count] = Allocation(cost, prefix, paragraph, endpoint)
        allocations = next_allocations
        if not allocations:
            break
    frontier = [{"lines": count, "minimum_cost": allocations[count].total}
                for count in sorted(allocations)]
    result = {"frontier": frontier}
    if requested is None:
        return result
    allocation = allocations.get(requested)
    if allocation is None:
        result["exact"] = {"status": "infeasible", "requested_lines": requested,
                           "reason": "line_count_unreachable" if frontier else "width_infeasible"}
        return result
    parts = []
    result["exact"] = {"status": "ok", "requested_lines": requested,
                       "total_cost": allocation.total}
    while allocation.previous is not None:
        part = allocation.paragraph.witness(allocation.last_line)
        parts.append(part["lines"])
        allocation = allocation.previous
    result["exact"]["lines"] = [line for part in reversed(parts) for line in part]
    return result


def compose(text, policy, exact_lines=None, frontier=False):
    validate(text)
    if exact_lines is not None and (type(exact_lines) is not int or exact_lines < 0):
        raise ValueError("exact line count must be a nonnegative integer")
    count_requested = exact_lines is not None or frontier
    paragraphs = []
    engines = {"optimal": {"status": "ok", "total_cost": 0, "lines": []},
               "greedy": {"status": "ok", "total_cost": 0, "lines": []}}
    for offset, raw, ending in segments(text):
        paragraph = Paragraph(raw, offset, ending, policy)
        if count_requested:
            paragraphs.append(paragraph)
        for name, layout in engines.items():
            if layout["status"] != "ok":
                continue
            part = paragraph.solve(name == "greedy")
            if part["status"] != "ok":
                engines[name] = part
                continue
            layout["lines"].extend(part["lines"])
            layout["total_cost"] += part["total_cost"]
    if count_requested:
        if engines["optimal"]["status"] == "ok":
            engines.update(count_layouts(paragraphs, exact_lines))
        else:
            engines["frontier"] = []
            if exact_lines is not None:
                engines["exact"] = {"status": "infeasible", "requested_lines": exact_lines,
                                   "reason": "width_infeasible"}
    return {"schema": 1, "policy": asdict(policy), "source_length": len(text), **engines}


def format_preview(report):
    sections = []
    for name in ("optimal", "greedy", "exact"):
        if name not in report:
            continue
        result = report[name]
        if name == "exact" and result["status"] != "ok":
            sections.append(f"[exact] {result['requested_lines']} lines: {result['reason']}")
            continue
        if result["status"] != "ok":
            sections.append(f"[{name}] infeasible at offset {result['furthest_reachable_offset']}, "
                            f"next span {result['next_span']!r}, minimum {result['minimum_next_line_quarters']}/4 cells")
            continue
        sections.append(f"[{name}] cost {result['total_cost']}")
        for line in result["lines"]:
            nonzero = " + ".join(f"{k}={v}" for k, v in line["charges"].items() if v)
            sections.append(f"{line['preview']}\n  {line['span']} {line['break']} | "
                            f"adjust {line['adjustment_quarters']}/4 | margin {line['right_margin_quarters']}/4 | {nonzero}")
    if "frontier" in report:
        sections.append("[frontier] lines | minimum cost")
        sections.extend(f"{row['lines']:5} | {row['minimum_cost']}" for row in report["frontier"])
    return "\n".join(sections)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", nargs="?", default="-", help="UTF-8 source file, or - for stdin")
    cli.add_argument("--width", type=int, required=True, help="column width in fixed character cells")
    cli.add_argument("--hyphen", type=int, default=45)
    cli.add_argument("--consecutive", type=int, default=160)
    cli.add_argument("--fitness-jump", type=int, default=70)
    cli.add_argument("--lines", type=int, help="optimize subject to this exact total line count")
    cli.add_argument("--frontier", action="store_true", help="list minimum cost for every feasible total line count")
    cli.add_argument("--json", action="store_true", help="emit machine-readable witnesses")
    args = cli.parse_args()
    try:
        policy = Policy(args.width, args.hyphen, args.consecutive, args.fitness_jump)
        data = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        report = compose(data.decode("utf-8"), policy, args.lines, args.frontier)
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else format_preview(report))
        return 0 if report.get("exact", report["optimal"])["status"] == "ok" else 1
    except (ValueError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
