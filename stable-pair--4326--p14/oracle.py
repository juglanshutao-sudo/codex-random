"""Small-instance oracle. This module does not import the production solver or audit."""

def preferred_to_partner(ranking, partner):
    if partner is None:
        return ranking
    return ranking[:ranking.index(partner)]


def allocations(profile):
    """Generate every individually rational partial injection, including the empty one."""
    right = profile["right"]
    people = list(profile["left"])

    def extend(index, pairs, taken):
        if index == len(people):
            yield pairs.copy()
            return
        person = people[index]
        yield from extend(index + 1, pairs, taken)
        for studio in profile["left"][person]:
            if person in right[studio] and studio not in taken:
                pairs.append((person, studio))
                taken.add(studio)
                yield from extend(index + 1, pairs, taken)
                taken.remove(studio)
                pairs.pop()

    yield from extend(0, [], set())


def blockers(profile, pairs):
    by_left = dict(pairs)
    by_right = {right: left for left, right in pairs}
    wishes_left = {(left, right) for left, prefs in profile["left"].items()
                   for right in preferred_to_partner(prefs, by_left.get(left))}
    wishes_right = {(left, right) for right, prefs in profile["right"].items()
                    for left in preferred_to_partner(prefs, by_right.get(right))}
    return wishes_left & wishes_right


def enumerate_stable(profile):
    if max(len(profile["left"]), len(profile["right"])) > 7:
        raise ValueError("穷举限每侧 7 位；较大实例请用 compare 或 audit")
    total = 0
    stable = []
    for pairs in allocations(profile):
        total += 1
        if not blockers(profile, pairs):
            stable.append(sorted([left, right] for left, right in pairs))
    return {"feasible_count": total, "stable_count": len(stable), "stable": sorted(stable)}
