"""Three in-memory interval join plans. A consumer may read their pairs lazily."""
import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator, NamedTuple


class Row(NamedTuple):
    id: str
    start: int
    end: int


class Pair(NamedTuple):
    left_id: str
    right_id: str
    start: int
    end: int


@dataclass
class Metrics:
    candidate_pairs: int = 0
    emitted_pairs: int = 0
    binary_comparisons: int = 0
    index_entries: int = 0
    endpoint_events: int = 0
    peak_active: int = 0
    forward_bounds: int = 0
    start_order_comparisons: int = 0

    def report(self, name: str):
        counters = asdict(self)
        if name != "forward":
            del counters["forward_bounds"], counters["start_order_comparisons"]
        return counters


def read_rows(path: Path) -> list[Row]:
    records = []
    ids = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        try:
            if next(reader, None) != ["id", "start", "end"]:
                raise ValueError(f"{path}:1: expected CSV header id,start,end")
            for fields in reader:
                if len(fields) != 3:
                    raise ValueError(f"{path}:{reader.line_num}: expected 3 columns")
                name, first, last = fields
                if not name.strip() or name in ids:
                    raise ValueError(f"{path}:{reader.line_num}: empty or repeated id {name!r}")
                try:
                    start, end = int(first), int(last)
                except ValueError:
                    raise ValueError(f"{path}:{reader.line_num}: endpoints must be integers") from None
                if end < start:
                    raise ValueError(f"{path}:{reader.line_num}: end precedes start")
                ids.add(name)
                records.append(Row(name, start, end))
        except csv.Error as error:
            raise ValueError(f"{path}:{reader.line_num}: {error}") from error
    return records


def overlap(left: Row, right: Row) -> Pair:
    return Pair(left.id, right.id, max(left.start, right.start), min(left.end, right.end))


def index_join(left: list[Row], right: list[Row], metrics: Metrics) -> Iterator[Pair]:
    """Binary-search the right start index, then test each candidate end."""
    index = sorted((r for r in right if r.start < r.end), key=lambda r: r.start)
    metrics.index_entries = len(index)
    return _probe_index(left, index, metrics)


def _probe_index(left, index, metrics):
    for query in left:
        if query.start == query.end:
            continue
        low, high = 0, len(index)
        while low < high:
            mid = (low + high) // 2
            metrics.binary_comparisons += 1
            if index[mid].start < query.end:
                low = mid + 1
            else:
                high = mid
        for pos in range(low):
            row = index[pos]
            metrics.candidate_pairs += 1
            if row.end > query.start:
                metrics.emitted_pairs += 1
                yield overlap(query, row)


def sweep_join(left: list[Row], right: list[Row], metrics: Metrics) -> Iterator[Pair]:
    """Visit the opposite live set once, when the later interval opens."""
    tables = (left, right)
    events = []
    for side, rows in enumerate(tables):
        for index, row in enumerate(rows):
            if row.start < row.end:
                # Ends sort ahead of starts. Left starts precede right starts at ties.
                events.extend(((row.start, 1, side, index), (row.end, 0, side, index)))
    events.sort()
    return _sweep_events(tables, events, metrics)


def _sweep_events(tables, events, metrics):
    active: tuple[dict[int, Row], dict[int, Row]] = ({}, {})
    for _, opening, side, index in events:
        metrics.endpoint_events += 1
        if not opening:
            del active[side][index]
            continue
        row = tables[side][index]
        active[side][index] = row
        metrics.peak_active = max(metrics.peak_active, len(active[0]) + len(active[1]))
        for other in active[1 - side].values():
            metrics.candidate_pairs += 1
            metrics.emitted_pairs += 1
            if side == 0:
                yield overlap(row, other)
            else:
                yield overlap(other, row)


def forward_join(left: list[Row], right: list[Row], metrics: Metrics) -> Iterator[Pair]:
    """Sort nonempty intervals by start; emit a pair from its earlier start."""
    tables = [sorted((r for r in rows if r.start < r.end), key=lambda r: r.start)
              for rows in (left, right)]
    return _scan_starts(tables, metrics)


def _scan_starts(tables, metrics):
    left, right = tables
    i = j = 0
    while i < len(left) and j < len(right):
        metrics.start_order_comparisons += 1
        if left[i].start <= right[j].start:
            first, others, cursor, left_first = left[i], right, j, True
            i += 1
        else:
            first, others, cursor, left_first = right[j], left, i, False
            j += 1
        while cursor < len(others):
            second = others[cursor]
            metrics.forward_bounds += 1
            if second.start >= first.end:
                break
            metrics.candidate_pairs += 1
            metrics.emitted_pairs += 1
            if left_first:
                yield overlap(first, second)
            else:
                yield overlap(second, first)
            cursor += 1


# Each factory builds its plan eagerly and returns a lazy result iterator.
PLANS = {"index": index_join, "sweep": sweep_join, "forward": forward_join}


def oracle(left: list[Row], right: list[Row]) -> Iterator[Pair]:
    for a in left:
        for b in right:
            start = max(a.start, b.start)
            end = min(a.end, b.end)
            if start < end:
                yield Pair(a.id, b.id, start, end)
