"""Input contract and finite-board cutting-stock search. All lengths are integer ticks."""
from dataclasses import dataclass
import hashlib
import json
import re


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def load_json(text):
    def object_pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=object_pairs)


def fields(value, keys, where):
    if type(value) is not dict or set(value) != set(keys.split()):
        raise ValueError(f"{where} must have exactly these fields: {keys}")


def integer(value, low, high, where):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{where} must be an integer in [{low}, {high}]")
    return value


def identifier(value, where):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value):
        raise ValueError(f"{where} needs 1–64 letters, digits, dots, hyphens or underscores")
    return value


@dataclass(frozen=True)
class Board:
    id: str
    length: int
    left: int
    right: int

    @property
    def usable(self):
        return self.length - self.left - self.right


@dataclass(frozen=True)
class Job:
    digest: str
    unit: str
    kerf: int
    boards: tuple
    parts: tuple  # tuples of (part ID, finished length, requested count)


def read_job(data):
    fields(data, "unit kerf stock parts", "job")
    unit = data["unit"]
    if type(unit) is not str or not re.fullmatch(r"[A-Za-z0-9./µ -]{1,24}", unit) or not unit.strip():
        raise ValueError("unit must name one linear measurement tick, e.g. mm or 0.1 mm")
    kerf = integer(data["kerf"], 0, 10**9, "kerf")
    boards, parts = [], []
    for group, maximum in (("stock", 80), ("parts", 64)):
        rows = data[group]
        if type(rows) is not list or len(rows) > maximum:
            raise ValueError(f"{group} must be an array with at most {maximum} rows")
        seen = set()
        for row in rows:
            keys = "id length left_trim right_trim" if group == "stock" else "id length count"
            fields(row, keys, group)
            name = identifier(row["id"], f"{group} id")
            if name in seen:
                raise ValueError(f"duplicate {group} id: {name}")
            seen.add(name)
            length = integer(row["length"], 1, 10**9, f"{name} length")
            if group == "stock":
                left, right = [integer(row[k], 0, length, k) for k in ("left_trim", "right_trim")]
                if left + right > length or any(0 < trim < kerf for trim in (left, right)):
                    raise ValueError(f"{name}: trim widths include their blade pass and must fit the board")
                boards.append(Board(name, length, left, right))
            else:
                parts.append((name, length, integer(row["count"], 1, 160, f"{name} count")))
    if sum(p[2] for p in parts) > 160:
        raise ValueError("at most 160 finished pieces per job")
    digest = hashlib.sha256(canonical(data).encode()).hexdigest()
    return Job(digest, unit, kerf, tuple(sorted(boards, key=lambda b: (-b.usable, b.length, b.id))),
               tuple(sorted(parts, key=lambda p: (-p[1], p[0]))))


def tail(left, length, kerf):
    if left == length:
        return 0
    if left >= length + kerf:
        return left - length - kerf
    return None


def greedy(job):
    """Best-fit descending, opening the shortest feasible raw board on ties."""
    remaining = [b.usable for b in job.boards]
    assignment = [[] for _ in remaining]
    for p, (_, length, count) in enumerate(job.parts):
        for _ in range(count):
            choices = []
            for i, board in enumerate(job.boards):
                after = tail(remaining[i], length, job.kerf)
                if after is not None:
                    choices.append((0 if assignment[i] else board.length, after, i))
            if not choices:
                return None
            _, after, i = min(choices)
            assignment[i].append(p)
            remaining[i] = after
    return [(i, tuple(row)) for i, row in enumerate(assignment) if row]


class BudgetReached(Exception):
    pass


MAX_BUDGET = 2_000_000


def homogeneous_capacity(board, length, kerf):
    """Maximum copies of this exact length on this board under the end rule."""
    copies = (board.usable + kerf) // (length + kerf)
    if copies:
        between = copies * length + (copies - 1) * kerf
        if 0 < board.usable - between < kerf:
            copies -= 1
    return copies


def coverage_tables(job):
    """Suffix 0/1 knapsack relaxation, one exact length class at a time.

    Table[s][i][q] is the cheapest objective for enough homogeneous slots of
    length s to cover q pieces using boards i onward. None means impossible.
    """
    demands = {}
    for _, length, count in job.parts:
        demands[length] = demands.get(length, 0) + count
    tables = {}
    for length, count in demands.items():
        rows = [[(0, 0)] + [None] * count]
        for board in reversed(job.boards):
            previous = rows[-1]
            slots = homogeneous_capacity(board, length, job.kerf)
            row = previous.copy()
            for need in range(1, count + 1):
                rest = previous[max(0, need - slots)]
                if slots and rest is not None:
                    candidate = (board.length + rest[0], 1 + rest[1])
                    if row[need] is None or candidate < row[need]:
                        row[need] = candidate
            rows.append(row)
        tables[length] = rows[::-1]
    return tables


def search(job, limit, version=3):
    integer(limit, 0, MAX_BUDGET, "budget")
    best = greedy(job)
    def score(plan):
        return (sum(job.boards[i].length for i, _ in plan), len(plan))

    bound = score(best) if best is not None else None
    explored = 0
    wanted = [p[2] for p in job.parts]
    sizes = [p[1] for p in job.parts]
    capacity = [0] * (len(job.boards) + 1)
    for i in reversed(range(len(job.boards))):
        capacity[i] = capacity[i+1] + job.boards[i].usable
    chosen = []
    tables = coverage_tables(job) if version >= 3 and limit and wanted else {}
    # Label identity stays in the certificate; equal sizes share a capacity bound.
    size_groups = {size: [p for p, n in enumerate(sizes) if n == size] for size in tables}

    def charge():
        nonlocal explored
        if explored >= limit:
            raise BudgetReached
        explored += 1

    def visit(index, missing, used):
        nonlocal best, bound
        charge()
        if missing == 0:
            candidate = (used, len(chosen))
            if bound is None or candidate < bound:
                bound, best = candidate, chosen.copy()
            return
        if index == len(job.boards) or missing > capacity[index]:
            return
        lower = (missing, 1)
        for size, labels in size_groups.items():
            quantity = sum(wanted[p] for p in labels)
            cover = tables[size][index][quantity]
            if cover is None:
                return
            # All size classes can share boards. Taking their maximum is safe;
            # adding their independent minima would count shared boards twice.
            lower = max(lower, cover)
        if bound is not None and (used + lower[0], len(chosen) + lower[1]) >= bound:
            return
        board = job.boards[index]
        row = []

        def patterns(first, left, filled):
            charge()
            for p in range(first, len(job.parts)):
                if wanted[p] == 0:
                    continue
                after = tail(left, sizes[p], job.kerf)
                if after is None:
                    continue
                wanted[p] -= 1
                row.append(p)
                patterns(p, after, filled + sizes[p])
                row.pop()
                wanted[p] += 1
            if row:
                chosen.append((index, tuple(row)))
                visit(index + 1, missing - filled, used + board.length)
                chosen.pop()

        if bound is None or used + board.length <= bound[0]:
            patterns(0, board.usable, 0)
        # If this one stays on the rack, any plan using an equivalent later stick
        # can be relabeled to use this one instead. Keep the used IDs as a prefix.
        next_index = index + 1
        if version >= 2:
            while next_index < len(job.boards):
                other = job.boards[next_index]
                if (other.length, other.usable) != (board.length, board.usable):
                    break
                next_index += 1
        visit(next_index, missing, used)

    # Empty demand is solved by the zero-board construction, independently of budget.
    done = True
    if wanted:
        try:
            visit(0, sum(a*b for a,b in zip(wanted, sizes)), 0)
        except BudgetReached:
            done = False
    status = ("optimal" if done else "feasible") if best is not None else ("infeasible" if done else "unknown")
    return best, {"status": status, "budget": limit, "work": explored, "complete": done}
