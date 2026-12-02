"""Check an observed strand segment against the planned needle-loading order."""
import re
from pattern import PatternError, compile_pattern, decode, positions


def transcript(text, palette):
    beads = []
    for n, line in enumerate(text.splitlines(), 1):
        for token in line.partition("#")[0].split():
            counted = re.fullmatch(r"([A-Z])\*([1-9][0-9]{0,3})", token)
            if counted:
                letters = counted[1] * int(counted[2])
            elif re.fullmatch("[A-Z]+", token):
                letters = token
            else:
                raise PatternError(f"transcript line {n}: expected letters or SYMBOL*count, found {token!r}")
            unknown = set(letters) - palette.keys()
            if unknown:
                raise PatternError(f"transcript line {n}: unknown symbols {sorted(unknown)}")
            if len(beads) + len(letters) > 12000:
                raise PatternError("transcript exceeds 12000 beads")
            beads.extend(letters)
    return "".join(beads)


def same_prefix(one, two):
    return next((i for i, (a, b) in enumerate(zip(one, two)) if a != b), min(len(one), len(two)))


def removable(longer, shorter):
    """Inclusive range of positions whose single removal produces shorter."""
    first = max(0, len(longer) - 1 - same_prefix(longer[::-1], shorter[::-1]))
    last = min(len(longer) - 1, same_prefix(longer, shorter))
    return (first, last) if first <= last else None


def audit(draft, observed_text, first, last):
    meta, rows, strand = decode(compile_pattern(draft))
    last = len(strand) if last is None else last
    if not 1 <= first <= last <= len(strand):
        raise PatternError(f"requested loading range must lie within 1..{len(strand)}")
    observed = transcript(observed_text, meta["palette"])
    expected = strand[first-1:last]
    cells = list(positions(meta, len(rows)))

    def address(idx):
        r, c = cells[-(first + idx)]
        return f"load {first+idx} (work round {r+1}, chart column {c+1})"

    report = [f"{meta['title']} | loading positions {first}-{last}",
              f"Planned {len(expected)} beads / observed {len(observed)} beads."]
    if expected == observed:
        return True, report + ["MATCH. Every observed color agrees in this range."]
    lead = same_prefix(expected, observed)
    if len(expected) == len(observed) and expected[lead+1:] == observed[lead+1:]:
        return False, report + [f"Substitution at {address(lead)}: expected {expected[lead]}, observed {observed[lead]}."]

    missing = len(expected) == len(observed) + 1
    extra = len(observed) == len(expected) + 1
    if missing or extra:
        longer, shorter = (expected, observed) if missing else (observed, expected)
        span = removable(longer, shorter)
        if span is not None:
            low, high = span
            if missing:
                report.append(f"Missing {longer[low]}. Candidate: {address(low)}.")
                if high > low:
                    report.append(f"Identical beads make every load position {first+low}-{first+high} equivalent, ending at {address(high)}.")
            else:
                report.append(f"Extra {longer[low]} at observed position {low+1} within this segment.")
                if high > low:
                    report.append(f"Identical beads make all observed positions {low+1}-{high+1} equivalent.")
                if low < len(expected):
                    report.append(f"Removing one restores alignment at {address(low)}.")
                else:
                    report.append(f"The extra bead follows {address(low-1)}.")
            return False, report

    report.append("Multiple bead edits are needed. Check the last verified range before assigning causes.")
    if lead < len(expected):
        actual = observed[lead] if lead < len(observed) else "end of transcription"
        report.append(f"First difference at {address(lead)}: expected {expected[lead]}, observed {actual}.")
    else:
        report.append(f"Transcription continues after {address(lead-1)}.")
    return False, report
