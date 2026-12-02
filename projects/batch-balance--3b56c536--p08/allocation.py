"""Pure bounded one-to-many allocation engine. Monetary arithmetic uses integers."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import combinations


@dataclass(frozen=True)
class Row:
    id: str
    day: date
    amount: int
    account: str
    currency: str


@dataclass(frozen=True)
class Limits:
    window: int = 3
    group: int = 3
    checks: int = 50000
    search: int = 100000


def same_book(bank, posting):
    return (bank.account, bank.currency) == (posting.account, posting.currency)


def eligible(bank, posting, window):
    return same_book(bank, posting) and abs((bank.day - posting.day).days) <= window


def check_locks(bank, ledger, locks, limits):
    used = set()
    for bank_id, group in sorted(locks.items()):
        if bank_id not in bank:
            raise ValueError(f"unknown locked bank ID {bank_id!r}")
        if not group or len(group) > limits.group:
            raise ValueError(f"{bank_id}: lock group outside group-size bound")
        for key in group:
            if key in used:
                raise ValueError(f"conflicting locks reuse posting {key!r}")
            if key not in ledger:
                raise ValueError(f"unknown locked posting {key!r}")
            used.add(key)
            if not eligible(bank[bank_id], ledger[key], limits.window):
                raise ValueError(f"{bank_id}: locked posting {key!r} outside account/currency/date scope")
        if sum(ledger[key].amount for key in group) != bank[bank_id].amount:
            raise ValueError(f"{bank_id}: locked group does not sum to statement amount")
    return used


def enumerate_groups(line, pool, limits):
    possible = tuple(post.id for post in pool if eligible(line, post, limits.window))
    found = []
    checked = 0
    amounts = {post.id: post.amount for post in pool}
    for size in range(1, min(limits.group, len(possible)) + 1):
        for candidate in combinations(possible, size):
            if checked >= limits.checks:
                return found, possible, checked, False
            checked += 1
            if sum(amounts[key] for key in candidate) == line.amount:
                found.append(candidate)
    return found, possible, checked, True


def conflict_components(links):
    """A capped line connects every eligible ID, including unexamined postings."""
    by_post = defaultdict(list)
    for bank_id, keys in links.items():
        for key in keys:
            by_post[key].append(bank_id)
    remaining = set(links)
    components = []
    for first in sorted(links):
        if first not in remaining:
            continue
        remaining.remove(first)
        stack = [first]
        component = []
        visited_keys = set()
        while stack:
            line = stack.pop()
            component.append(line)
            for key in links[line]:
                if key in visited_keys:
                    continue
                visited_keys.add(key)
                for other in by_post[key]:
                    if other in remaining:
                        remaining.remove(other)
                        stack.append(other)
        components.append(sorted(component))
    return components


@dataclass
class SearchBudget:
    maximum: int
    checks: int = 0

    def charge(self):
        if self.checks >= self.maximum:
            return False
        self.checks += 1
        return True


def optimize(lines, choices, budget, other=None, needed=None):
    """Iterative disjoint search. A proof query seeks a full-size alternative.
    
    Each proposed edge, including rejected overlaps, costs one search step.
    Frames represent partial allocations and never recurse on Python's stack.
    """
    order = sorted(lines, key=lambda key: (len(choices[key]), key))
    best = {key: () for key in lines}
    best_score = 0
    if other is not None:
        best = None
        best_score = -1
    path = {}
    used = set()
    score = 0

    def options(key):
        for option in choices[key]:
            yield option
        yield ()

    stack = [iter(options(order[0]))]
    while stack:
        depth = len(stack) - 1
        key = order[depth]
        option = next(stack[-1], None)
        if option is None:
            stack.pop()
            if stack:
                parent = order[depth - 1]
                gone = path.pop(parent)
                used.difference_update(gone)
                score -= bool(gone)
            continue
        if not budget.charge():
            return best, best_score, False
        if other is not None and key == other[0] and option == other[1]:
            continue
        if not used.isdisjoint(option):
            continue
        subtotal = score + bool(option)
        ceiling = subtotal + len(order) - depth - 1
        if ceiling <= best_score or (needed is not None and ceiling < needed):
            continue
        if depth == len(order) - 1:
            best = {**path, key: option}
            best_score = subtotal
            if best_score == len(order) or (needed is not None and best_score >= needed):
                return best, best_score, True
        else:
            path[key] = option
            score = subtotal
            used.update(option)
            stack.append(iter(options(order[depth + 1])))
    return best, best_score, True


def solve(bank, ledger, limits, locks=None):
    locks = {key: tuple(sorted(group)) for key, group in (locks or {}).items()}
    used = check_locks(bank, ledger, locks, limits)
    pools = defaultdict(list)
    for post in sorted(ledger.values(), key=lambda row: row.id):
        if post.id not in used:
            pools[(post.account, post.currency)].append(post)

    choices, links, enumeration = {}, {}, {}
    for key in sorted(set(bank) - locks.keys()):
        line = bank[key]
        groups, possible, checked, finished = enumerate_groups(
            line, pools[(line.account, line.currency)], limits)
        choices[key] = groups
        links[key] = sorted({p for group in groups for p in group}) if finished else possible
        enumeration[key] = dict(eligible=len(possible), combinations_checked=checked,
                                exact_groups_found=len(groups), complete=finished)

    components = []
    states = {key: "locked" for key in locks}
    chosen = dict(locks)
    floor = ceiling = len(locks)
    for lines in conflict_components(links):
        budget = SearchBudget(limits.search)
        base, score, optimized = optimize(lines, choices, budget)
        enumerated = all(enumeration[key]["complete"] for key in lines)
        proven = optimized and enumerated
        # Full cardinality is an objective certificate even after truncation,
        # but the omitted groups can still change every uniqueness conclusion.
        upper = score if proven else len(lines)
        floor += score
        ceiling += upper
        chosen.update(base)
        alternatives = []
        for key in lines:
            if not proven:
                states[key] = "incomplete"
            elif not choices[key]:
                states[key] = "unmatched"
            else:
                alt, _, finished = optimize(lines, choices, budget, (key, base[key]), score)
                if alt is not None:
                    states[key] = "ambiguous"
                    alternatives.append(dict(for_bank=key, allocation=alt))
                elif finished:
                    states[key] = "forced" if base[key] else "unmatched"
                else:
                    states[key] = "incomplete"
        components.append(dict(banks=lines, score_lower=score, score_upper=upper,
                               enumeration_complete=enumerated, optimizer_finished=optimized,
                               search_steps=budget.checks, primary=base, alternatives=alternatives))
    return dict(complete="incomplete" not in states.values(), matched_lower=floor,
                matched_upper=ceiling, states=states, chosen=chosen,
                components=components, enumeration=enumeration)
