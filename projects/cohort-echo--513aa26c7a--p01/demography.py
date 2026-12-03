"""Single-year population counts on a common enumeration anniversary."""
from fractions import Fraction
from math import sqrt

AGES = range(23, 63)
MIN_SCORE_PAIRS = 8


def shifted(counts, years):
    return {age + years: count for age, count in counts.items()}


def reported(counts, fraction):
    """Round a deterministic fraction of each cell; half a person rounds up."""
    result = {age: 0 for age in range(min(counts), max(counts) + 1)}
    for age, count in counts.items():
        moved = int(count * fraction + Fraction(1, 2))
        target = 5 * ((age + 2) // 5)
        result[age] += count - moved
        result[target] = result.get(target, 0) + moved
    assert sum(result.values()) == sum(counts.values())
    return result


def complete(counts, last_age):
    return {age: counts.get(age, 0) for age in range(last_age + 1)}


def simulate(year, gap, base, fraction, birth_year, extra, matched=False):
    if not (1 <= year <= 9999 and 1 <= gap <= 100 and year + gap <= 9999):
        raise ValueError("普查年份须为 1–9999，间隔须为 1–100 年")
    if base <= 0 or extra < 0 or not 0 <= fraction <= 1:
        raise ValueError("基数须为正整数，队列增量须非负，比例须在 0–1 内")
    if extra and (birth_year is None or year - birth_year not in range(101)):
        raise ValueError("请指定首次普查时年龄为 0–100 岁的出生队列")
    original = {age: base for age in range(101)}
    if extra:
        original[year - birth_year] += extra

    # The exact same first histogram can itself be a truthful birth-cohort profile.
    # In the alternative world these are true counts and nobody ever misreports.
    first_true = reported(original, fraction) if matched else original
    second_true = shifted(first_true, gap)
    rate = Fraction(0) if matched else fraction
    truth, observed = {}, {}
    for date, counts in [(year, first_true), (year + gap, second_true)]:
        rec = reported(counts, rate)
        highest = max(max(rec), max(counts))
        truth[date], observed[date] = complete(counts, highest), complete(rec, highest)
    return truth, observed


def whipple(counts):
    total = sum(counts[a] for a in AGES)
    preferred = sum(counts[a] for a in AGES if a % 5 == 0)
    return {"window_population": total, "preferred_population": preferred,
            "index": 500 * preferred / total if total else None}


def digit_profile(counts):
    # Every last digit occurs at four ages in 23..62, so equal single-age counts
    # give ten equal shares here. This is a descriptive histogram, without blending.
    total = sum(counts[a] for a in AGES)
    digits = [sum(counts[a] for a in AGES if a % 10 == d) for d in range(10)]
    return [{"digit": d, "count": n, "share": n / total if total else None}
            for d, n in enumerate(digits)]


def local_profile(counts):
    result = {}
    for age in AGES:
        neighbors = [counts.get(a) for a in range(age - 2, age + 3)]
        if None in neighbors:
            continue
        mean = sum(neighbors) / 5
        if mean:
            result[age] = (mean, (counts[age] - mean) / mean)
    return result


def rms(values):
    return sqrt(sum(value * value for value in values) / len(values))


def compare(tables):
    y1, y2 = sorted(tables)
    gap = y2 - y1
    a, b = tables[y1], tables[y2]
    profiles = [local_profile(a), local_profile(b)]
    r1, r2 = profiles
    # Both distances use exactly the same first-wave cells, including at the edges.
    support = [i for i in AGES if i in r1 and i in r2 and i + gap in r2]
    first = [r1[i][1] for i in support]
    age = [r2[i][1] for i in support]
    birth = [r2[i + gap][1] for i in support]
    signals = {key: rms(vector) if vector else None for key, vector in
               [("first", first), ("second_at_same_age", age), ("second_at_same_cohort", birth)]}
    scores = {"age_distance": None, "birth_distance": None, "signal": None}
    label, reason = "ambiguous", "insufficient_pairs"
    if len(support) >= MIN_SCORE_PAIRS:
        da = rms([x - y for x, y in zip(first, age)])
        db = rms([x - y for x, y in zip(first, birth)])
        scores = {"age_distance": da, "birth_distance": db, "signal": rms(first + age + birth)}
        winner = age if da < db else birth
        # A strong feature visible only in the losing slice cannot establish a match.
        if signals["first"] < 0.02:
            reason = "weak_first_wave_signal"
        elif abs(da - db) <= max(0.03, 0.25 * max(da, db)):
            reason = "similar_distances"
        elif rms(winner) < 0.02:
            reason = "weak_matching_second_signal"
        elif min(da, db) > 0.7 * rms(first + winner):
            reason = "poor_fit"
        else:
            label = "age_locked" if da < db else "cohort_locked"
            reason = "lower_residual_distance"

    age_rows, birth_rows = [], []
    def cell(counts, profile, age):
        if age not in AGES:
            return [None, None, None]
        return [counts[age], *profile.get(age, (None, None))]
    for i in AGES:
        age_rows.append([i, *cell(a, r1, i), *cell(b, r2, i), int(i in support)])
    edges = {"exiting_population_first": 0, "entering_population_second": 0,
             "exiting_cohorts": [], "entering_cohorts": []}
    for birth_year in sorted({y - age for y in [y1, y2] for age in AGES}):
        i, j = y1 - birth_year, y2 - birth_year
        status = "overlap"
        if i not in AGES:
            status = "entering"
            edges["entering_population_second"] += b[j]
            edges["entering_cohorts"].append(birth_year)
        elif j not in AGES:
            status = "exiting"
            edges["exiting_population_first"] += a[i]
            edges["exiting_cohorts"].append(birth_year)
        birth_rows.append([birth_year, status, i, j, *cell(a, r1, i),
                           *cell(b, r2, j), int(i in support)])
    summary = {"years": [y1, y2], "gap": gap, "window": [23, 62],
               "whipple": {str(y): whipple(tables[y]) for y in [y1, y2]},
               "digit_profile": {str(y): digit_profile(tables[y]) for y in [y1, y2]},
               "diagnosis": label, "reason": reason, "scores": scores,
               "signal_rms": signals, "score_first_ages": support, "edges": edges,
               "five_year_phase_overlap": gap % 5 == 0}
    return summary, age_rows, birth_rows
