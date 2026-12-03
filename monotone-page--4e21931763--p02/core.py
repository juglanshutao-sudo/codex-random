"""Exact online updating on a fixed monotone binary page."""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
import json
from math import log2
from pathlib import Path


@dataclass(frozen=True)
class Book:
    name: str
    cells: int
    symbols: int
    decode: tuple

    def __post_init__(self):
        if type(self.cells) is not int or not 1 <= self.cells <= 10:
            raise ValueError("cells must be an integer from 1 to 10")
        if type(self.symbols) is not int or not 2 <= self.symbols <= 2**self.cells:
            raise ValueError("symbols must be an integer from 2 to 2^cells")
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("name must be nonempty text")
        if len(self.decode) != 2**self.cells:
            raise ValueError("decode needs one entry for every state")
        for m in self.decode:
            if m is not None and (type(m) is not int or not 0 <= m < self.symbols):
                raise ValueError("decode entries must be null or in 0..symbols-1")
        if set(range(self.symbols)) - set(self.decode):
            raise ValueError("each symbol needs at least one decoded state")


def syndrome(name, columns):
    values = [0]
    for column in columns:
        values += [m ^ column for m in values]
    return Book(name, len(columns), 1 << max(columns).bit_length(), tuple(values))


def cyclic_five():
    values = [None] * 32
    for m in range(5):
        for base in ("10000", "01001", "00110", "01111", "10110", "11001"):
            state = int(base[m:] + base[:m], 2)
            assert values[state] is None
            values[state] = m
    return Book("klarner5", 5, 5, tuple(values))


BOOKS = {
    "rs3": syndrome("rs3", (3, 2, 1)),
    "klarner5": cyclic_five(),
    "linear7": syndrome("linear7", range(1, 8)),
    "extended9": syndrome("extended9", (1, 2, 3, 4, 5, 6, 7, 1, 2)),
}


def load_book(source):
    if source in BOOKS:
        return BOOKS[source]
    obj = json.loads(Path(source).read_text())
    if not isinstance(obj, dict) or not isinstance(obj.get("decode"), list):
        raise ValueError("expected a JSON object with a decode array")
    try:
        return Book(obj["name"], obj["cells"], obj["symbols"], tuple(obj["decode"]))
    except KeyError as exc:
        raise ValueError(f"missing codebook field {exc}") from exc


POLICIES = ("minflip", "maximin", "minflip-expect", "expect")


class Analysis:
    def __init__(self, book, policy):
        if policy not in POLICIES:
            raise ValueError("unknown policy")
        self.book = book
        self.policy = policy
        n = 1 << book.cells
        self.choice = [[None] * book.symbols for _ in range(n)]
        self.guarantee = [0] * n
        self.mean = [Fraction(0)] * n
        for s in reversed(range(n)):
            self._solve(s, n - 1)

    def _solve(self, s, mask):
        # Proper supersets have larger integer value and are already solved.
        free = mask ^ s
        extra = free
        row = self.choice[s]
        current = self.book.decode[s]
        while extra:
            t = s | extra
            m = self.book.decode[t]
            if m is not None and m != current:
                if row[m] is None or self._key(t) > self._key(row[m]):
                    row[m] = t
            extra = (extra - 1) & free
        terms = [t for m, t in enumerate(row) if m != current]
        self.guarantee[s] = min(0 if t is None else 1 + self.guarantee[t] for t in terms)
        self.mean[s] = sum((1 + self.mean[t] for t in terms if t is not None),
                           Fraction(0)) / len(terms)
        if current is not None:
            row[current] = s

    def _key(self, t):
        if self.policy == "minflip-expect":
            return -t.bit_count(), self.mean[t], -t
        primary = 0
        if self.policy == "maximin":
            primary = self.guarantee[t]
        elif self.policy == "expect":
            primary = self.mean[t]
        return primary, -t.bit_count(), -t

    def witness(self):
        """A shortest failing request sequence for this deterministic encoder."""
        s = 0
        messages = []
        while True:
            for m, t in enumerate(self.choice[s]):
                if t == s:
                    continue
                remaining = 0 if t is None else 1 + self.guarantee[t]
                if remaining == self.guarantee[s]:
                    break
            messages.append(m)
            if t is None:
                return messages
            s = t

    def trace(self, messages):
        n = self.book.cells
        s = 0
        log = []
        for i, m in enumerate(messages, 1):
            if type(m) is not int or not 0 <= m < self.book.symbols:
                raise ValueError(f"request {i} outside 0..{self.book.symbols - 1}")
            t = self.choice[s][m]
            log.append(dict(step=i, request=m, before=format(s, f"0{n}b"),
                            after=None if t is None else format(t, f"0{n}b"),
                            read=None if t is None else self.book.decode[t],
                            flips=0 if t is None else (s ^ t).bit_count(),
                            accepted=t is not None))
            if t is None:
                break
            s = t
        return log

    def summary(self):
        n, q = self.book.cells, self.book.symbols
        g = self.guarantee[0]
        return dict(book=self.book.name, cells=n, symbols=q, policy=self.policy,
                    raw_fresh_slots=n // (q - 1).bit_length(), guaranteed=g,
                    guaranteed_bits_per_cell=g * log2(q) / n,
                    mean_changes=str(self.mean[0]), mean_decimal=round(float(self.mean[0]), 8),
                    shortest_failure=self.witness())


def first_event(analysis, matches):
    """Shortest request prefix to an edge under a fixed policy, BFS from blank."""
    queue = deque([0])
    parent = {0: None}
    while queue:
        s = queue.popleft()
        for m, t in enumerate(analysis.choice[s]):
            if t is None or t == s:
                continue
            if matches(s, m):
                prefix = [m]
                previous = s
                while parent[previous] is not None:
                    previous, request = parent[previous]
                    prefix.append(request)
                return s, m, prefix[::-1]
            if t not in parent:
                parent[t] = (s, m)
                queue.append(t)
    return None


def diagnose(book):
    greedy = Analysis(book, "minflip")
    local = Analysis(book, "minflip-expect")
    full = Analysis(book, "expect")
    # Full-optimal ties already prefer fewer flips. A more costly choice here
    # therefore certifies a strict loss from every minimum-cost action.
    needed = {(s, m) for s, row in enumerate(full.choice) for m, t in enumerate(row)
              if t is not None and t.bit_count() > local.choice[s][m].bit_count()}

    def certificate(event):
        if event is None:
            return None
        s, m, prefix = event
        candidates = [t for t, value in enumerate(book.decode) if value == m and t & s == s]
        cost = min((t ^ s).bit_count() for t in candidates)
        min_cost = [t for t in candidates if (t ^ s).bit_count() == cost]

        def action(a):
            t = a.choice[s][m]
            return dict(after=format(t, f"0{book.cells}b"), flips=(s ^ t).bit_count(),
                        continuation_under_policy=str(a.mean[t]))

        return dict(requests=prefix, before=format(s, f"0{book.cells}b"), request=m,
                    minimum_flips=cost, actions={a.policy: action(a) for a in (greedy, local, full)},
                    best_minimum_cost_continuation_with_full_future=str(max(full.mean[t] for t in min_cost)),
                    full_continuation=str(full.mean[full.choice[s][m]]))

    greedy_difference = first_event(greedy, lambda s, m: local.choice[s][m] != greedy.choice[s][m])
    first_required = first_event(full, lambda s, m: (s, m) in needed)
    return dict(book=book.name, greedy_mean=str(greedy.mean[0]),
                best_minflip_mean=str(local.mean[0]), unrestricted_mean=str(full.mean[0]),
                tie_gain=str(local.mean[0] - greedy.mean[0]),
                extra_flip_gain=str(full.mean[0] - local.mean[0]),
                strict_extra_pairs_all_states=len(needed),
                first_greedy_tie_difference=certificate(greedy_difference),
                first_required_extra_on_optimal_path=certificate(first_required))
