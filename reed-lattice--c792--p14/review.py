"""Locate and prioritize uncertain interior word boundaries under a fitted model."""
import heapq
import math


def boundary_shares(decoder, text, suffix):
    # prefix[i] aggregates all words ending just before code point i.
    prefix = [-math.inf] * (len(text) + 1)
    prefix[0] = 0.
    for i in range(len(text)):
        for edge in decoder.edges(text, i):
            score = prefix[i] + edge.log_weight
            previous = prefix[edge.end]
            high, low = max(score, previous), min(score, previous)
            prefix[edge.end] = high + math.log1p(math.exp(low - high))
    rows = []
    for i in range(1, len(text)):
        share = min(1., math.exp(prefix[i] + suffix[i] - suffix[0]))
        entropy = 0.
        if 0. < share < 1.:
            entropy = -share * math.log2(share) - (1. - share) * math.log2(1. - share)
        rows.append({"offset": i, "cut_share": share, "entropy_bits": entropy})
    return rows


def review_queue(decoder, input_file, limit):
    if not 1 <= limit <= 10000:
        raise ValueError("limit must be between 1 and 10000")
    line_count = 0

    def candidates():
        nonlocal line_count
        with input_file.open(encoding="utf-8") as source:
            for line_no, raw in enumerate(source, start=1):
                text = raw.rstrip("\n")
                if not text:
                    continue
                try:
                    analysis = decoder.inspect(text, 1, include_boundaries=True)
                except ValueError as err:
                    raise ValueError(f"review line {line_no}: {err}") from err
                line_count += 1
                cuts = analysis["boundaries"]
                focus = max(cuts, key=lambda c: c["entropy_bits"], default=None)
                tokens = analysis["paths"][0]["tokens"]
                yield {"line": line_no, "text": text, "tokens": [t["token"] for t in tokens],
                       "focus": focus, "unknown_chars": sum(t["kind"] == "unknown-char" for t in tokens)}

    def priority(row):
        entropy = row["focus"]["entropy_bits"] if row["focus"] else 0.
        return (-entropy, row["line"])

    rows = heapq.nsmallest(limit, candidates(), key=priority)
    if not line_count:
        raise ValueError("review input contains no nonempty lines")
    return {"model": decoder.identity, "lines_scored": line_count, "limit": limit, "queue": rows,
            "criterion": "Highest binary entropy of an interior boundary, then input line order."}


def render_queue(result):
    print(f"Reviewing {len(result['queue'])} of {result['lines_scored']} spellings")
    print(" line   offset   cut share    entropy   unknown   best split")
    for row in result["queue"]:
        cut = row["focus"]
        if cut:
            position = f"{cut['offset']:>6}   {cut['cut_share']:>8.3%}   {cut['entropy_bits']:>6.3f}b"
        else:
            position = "     —          —         —"
        print(f"{row['line']:>5}   {position}   {row['unknown_chars']:>7}   {' '.join(row['tokens'])}")
    print("Offsets count Unicode code points from the start. Entropy measures disagreement among model paths.")
