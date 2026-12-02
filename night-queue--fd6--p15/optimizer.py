"""Exact subset search. Distinct labels can trade finish, total slew and tie order."""
from dataclasses import dataclass
from model import duration, leg_matrix, slot


class CapacityError(RuntimeError):
    pass


@dataclass(frozen=True)
class Label:
    finish: int
    slew: int
    route: tuple


EMPTY = Label(0, 0, ())


def dominates(left, right):
    if left.finish > right.finish or left.slew > right.slew:
        return False
    # Future waits can erase a time advantage. Preserve lexicographically earlier
    # prefixes whenever accumulated slew can tie after the same continuation.
    return left.slew < right.slew or left.route <= right.route


def objective(score, label):
    return (-score, label.finish, label.slew, label.route)


def transitions(night, route, matrix):
    """Materialize the selected path as contiguous segments, including idle time."""
    now, previous, spent = 0, len(night.targets), 0
    segments = []
    for i in route:
        target = night.targets[i]
        leg = matrix[previous][i]
        arrival = now + duration(leg, night.rate)
        if leg:
            segments.append(dict(kind="slew", start_s=now, end_s=arrival,
                                 from_id=None if previous == len(night.targets) else night.targets[previous].id,
                                 to_id=target.id, arcsec=leg))
        begin, window = slot(target, arrival)
        if begin > arrival:
            segments.append(dict(kind="wait", start_s=arrival, end_s=begin, for_id=target.id))
        now = begin + target.exposure
        segments.append(dict(kind="expose", start_s=begin, end_s=now, target=target.id,
                             window_index=window))
        previous, spent = i, spent + leg
    if now < night.seconds:
        segments.append(dict(kind="idle", start_s=now, end_s=night.seconds))
    return segments


def solve(night, *, label_limit=500_000):
    n = len(night.targets)
    legs = leg_matrix(night)
    best = objective(0, EMPTY)
    forced = [None] * n
    layer = {(0, n): [EMPTY]}
    kept, expanded, largest, tradeoffs = 1, 0, 1, 0
    for _ in range(n + 1):
        next_layer = {}
        for (mask, last), labels in layer.items():
            score = sum(t.priority for i, t in enumerate(night.targets) if mask & (1 << i))
            for label in labels:
                expanded += 1
                cand = objective(score, label)
                best = min(best, cand)
                for i in label.route:
                    if forced[i] is None or cand < forced[i]:
                        forced[i] = cand
                for i, target in enumerate(night.targets):
                    if mask & (1 << i):
                        continue
                    leg = legs[last][i]
                    spent = label.slew + leg
                    if spent > night.budget:
                        continue
                    arrival = label.finish + duration(leg, night.rate)
                    opening = slot(target, arrival)
                    if opening is None:
                        continue
                    new = Label(opening[0] + target.exposure, spent, label.route + (i,))
                    front = next_layer.setdefault((mask | (1 << i), i), [])
                    if any(dominates(old, new) for old in front):
                        continue
                    front[:] = [old for old in front if not dominates(new, old)]
                    front.append(new)
                    kept += 1
                    if kept > label_limit:
                        raise CapacityError(f"search exceeded {label_limit:,} admitted labels; "
                                            "no complete optimum available")
        largest = max([largest] + [len(front) for front in next_layer.values()])
        tradeoffs += sum(len(front) > 1 for front in next_layer.values())
        layer = next_layer
        if not layer:
            break
    _, finish, slew, route = best
    def ids(indices):
        return [night.targets[i].id for i in indices]

    omissions = []
    for i, target in enumerate(night.targets):
        if i in route:
            continue
        leg = legs[n][i]
        reach = duration(leg, night.rate)
        fit = slot(target, reach)
        row = dict(target=target.id, direct_arcsec=leg, direct_arrival_s=reach,
                   direct_within_budget=leg <= night.budget,
                   direct_window_index=fit[1] if fit is not None else None)
        alternate = forced[i]
        if alternate is None:
            row["reason"] = "no feasible route contains target"
        else:
            row.update(reason="best containing route loses objective tie-break"
                       if alternate[0] == best[0] else "including target reduces best priority",
                       priority_cost=alternate[0]-best[0], best_with_priority=-alternate[0],
                       best_with_finish_s=alternate[1], best_with_slew_arcsec=alternate[2],
                       best_with_route=ids(alternate[3]))
        omissions.append(row)
    return dict(format="night-queue/1", manifest_sha256=night.digest,
                priority=-best[0], finish_s=finish, slew_arcsec=slew, route=ids(route),
                timeline=transitions(night, route, legs), omissions=omissions,
                search=dict(labels_expanded=expanded, labels_admitted=kept,
                            largest_front=largest, multistate_keys=tradeoffs))
