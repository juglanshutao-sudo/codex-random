"""Count whole-stanza completions after a single edit at a chosen line."""
from copy import deepcopy
from math import prod
from string import ascii_uppercase

from inside import LineChart
from manuscript import require
from stanza import assignment_counter, exact_number


def adjacent_meters(meter):
    """Yield distinct valid neighbors and the first 1-based edit producing each."""
    edits = {}
    for i, bit in enumerate(meter):
        other = "0" if bit == "1" else "1"
        edits[meter[:i] + other + meter[i + 1:]] = ("flip", i + 1)
        if len(meter) > 1:
            edits.setdefault(meter[:i] + meter[i + 1:], ("delete", i + 1))
    if len(meter) < 24:
        for i in range(len(meter) + 1):
            for bit in "01":
                edits.setdefault(meter[:i] + bit + meter[i:], ("insert", i + 1))
    return edits


def context_counts(stanza, line, scheme):
    """For each ending family, count assignments and derivations of ALL other lines."""
    target = scheme[line]
    siblings = [i for i, letter in enumerate(scheme) if i != line and letter == target]
    others = []
    for label in dict.fromkeys(scheme):
        if label != target:
            indices = [i for i, letter in enumerate(scheme) if letter == label]
            others.append([prod(stanza.line_mass[i][f] for i in indices)
                           for f in range(len(stanza.families))])
    assignments = assignment_counter(others)
    return [prod(stanza.line_mass[i][f] for i in siblings) * assignments(0, 1 << f)
            for f in range(len(stanza.families))]


def diagnose(stanza, number):
    require(1 <= number <= len(stanza.lines), "line number outside the form")
    i = number - 1
    spec = stanza.lines[i]
    context = context_counts(stanza, i, stanza.scheme)
    chart = stanza.charts[i]
    diagnostic = {"line": number, "root": spec["root"], "meter": spec["meter"],
                  "scheme": stanza.scheme, "before_mass": exact_number(stanza.mass),
                  "reason": stanza.reason(), "endings": [], "repairs": []}
    for f, family in enumerate(stanza.families):
        diagnostic["endings"].append({"family": family,
                                      "line_mass": exact_number(stanza.line_mass[i][f]),
                                      "other_lines_mass": exact_number(context[f])})
    if not any(stanza.line_mass[i]) and chart.total(None):
        word = chart.unrank(None, 0)["words"][-1]
        diagnostic["unlabelled_ending"] = word

    def record(edit, changed, outside):
        masses = [changed.total(fam) * n if n else 0
                  for fam, n in zip(stanza.families, outside)]
        total = sum(masses)
        if total:
            f = next(k for k, n in enumerate(masses) if n)
            family = stanza.families[f]
            words = changed.unrank(family, 0)["words"]
            diagnostic["repairs"].append({**edit, "mass": exact_number(total), "family": family,
                                          "witness": " ".join(w["text"] for w in words)})

    if any(context):
        for meter, (operation, position) in adjacent_meters(spec["meter"]).items():
            candidate = LineChart(stanza.source, spec["root"], meter)
            record({"field": "meter", "value": meter, "operation": operation, "position": position},
                   candidate, context)
    if any(stanza.line_mass[i]):
        # Renaming a singleton to another fresh letter leaves the equality partition unchanged.
        letter = stanza.scheme[i]
        choices = [label for label in stanza.labels if label != letter]
        if stanza.scheme.count(letter) > 1 and len(stanza.labels) < 8:
            choices.append(next(label for label in ascii_uppercase if label not in stanza.labels))
        for new in choices:
            scheme = stanza.scheme[:i] + new + stanza.scheme[i + 1:]
            record({"field": "scheme", "value": scheme, "operation": "relabel", "position": number},
                   chart, context_counts(stanza, i, scheme))
    for index, repair in enumerate(diagnostic["repairs"], 1):
        repair["id"] = index
    return diagnostic


def apply_repair(source, report, index):
    require(1 <= index <= len(report["repairs"]), "repair id outside this report")
    choice = report["repairs"][index - 1]
    result = deepcopy(source)
    if choice["field"] == "meter":
        result["form"]["lines"][report["line"] - 1]["meter"] = choice["value"]
    else:
        result["form"]["scheme"] = choice["value"]
    return result
