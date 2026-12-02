"""Conservative, literal reanchoring over logical Unicode code points."""
from itertools import combinations

CONTEXT = 32

def occurrences(text, quote):
    """Include overlaps such as positions zero and one of 'aa' in 'aaa'."""
    index = text.find(quote)
    while index != -1:
        yield index
        index = text.find(quote, index + 1)

def flanks(text, start, end, width=CONTEXT):
    return (text[max(0, start-width):start], text[end:end+width])

def fits(text, start, length, prefix, suffix):
    return (start >= len(prefix) and text.startswith(prefix, start - len(prefix))
            and text.startswith(suffix, start + length))

def evaluate(old, new, position, quote, prefix, suffix):
    """A witness has to select the same single occurrence in each snapshot."""
    old_hits = list(occurrences(old, quote))
    hits = list(occurrences(new, quote))
    if old == new:
        return "confirmed", position, hits, "same logical snapshot"
    if not hits:
        return "lost", None, hits, "exact quotation absent"
    if len(old_hits) == len(hits) == 1 and fits(new, hits[0], len(quote), prefix, suffix):
        return "confirmed", hits[0], hits, "unique literal in both snapshots; supplied context agrees"

    # Try only full immediate context. Include both sides together for cases
    # where each side alone also occurs beside a different quotation.
    left, right = flanks(old, position, position + len(quote))
    sides = [("prefix", left), ("suffix", right)]
    winners = {}
    for count in (1, 2):
        for group in combinations(sides, count):
            if not all(value for _, value in group):
                continue
            context = dict(group)
            before = context.get("prefix", "")
            after = context.get("suffix", "")
            if len(before) < len(prefix):
                before = prefix
            if len(after) < len(suffix):
                after = suffix
            source_matches = [i for i in old_hits if fits(old, i, len(quote), before, after)]
            if source_matches != [position]:
                continue
            target_matches = [i for i in hits if fits(new, i, len(quote), before, after)]
            if len(target_matches) == 1:
                winners[target_matches[0]] = "unique literal and context in both snapshots"
    # Supplied contexts shorter than the 32-code-point preview can be enough.
    if prefix or suffix:
        a = [i for i in old_hits if fits(old, i, len(quote), prefix, suffix)]
        b = [i for i in hits if fits(new, i, len(quote), prefix, suffix)]
        if a == [position] and len(b) == 1:
            winners[b[0]] = "unique supplied context in both snapshots"
    if len(winners) == 1:
        selected, reason = next(iter(winners.items()))
        return "confirmed", selected, hits, reason
    return ("ambiguous" if len(hits) > 1 else "review", None, hits,
            "conflicting or insufficient context to establish occurrence identity")
