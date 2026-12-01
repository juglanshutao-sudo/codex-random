"""Compact plain-text worksheet with JSON-quoted PO values."""
import json


def quoted(value):
    return json.dumps(value, ensure_ascii=False)


def worksheet(report):
    blocking = []
    splits = []
    for entry in report['entries']:
        for slot in entry['slots']:
            if slot['status'] != 'copied':
                blocking.append((entry, slot))
            elif slot['split_review']:
                splits.append((entry, slot))
    p = report['proof']
    lines = [
        'Plural Bridge release worksheet',
        f"Old selector  {report['old_rule']}",
        f"New selector  {report['new_rule']}",
        f"Checked all nonnegative counts using a prefix of {p['tail_start']} and period {p['tail_period']}.",
        f"Unresolved slots: {len(blocking)}. Copied slots requiring split review: {len(splits)}.",
    ]
    for heading, items in [('Resolve before clearing the fuzzy flag', blocking),
                           ('Check wording of copied split classes', splits)]:
        lines.extend(['', heading, '-' * len(heading)])
        if not items:
            lines.append('None.')
        for entry, slot in items:
            fuzzy = 'fuzzy' if entry['candidate_fuzzy'] else 'non-fuzzy'
            lines.append(f"Context {quoted(entry['context'])} | msgid {quoted(entry['msgid'])} | plural {quoted(entry['msgid_plural'])}")
            lines.append(f"  New slot {slot['new']} ({slot['status']}, entry {fuzzy}) = {quoted(slot['output'])}")
            for edge in slot['candidates']:
                text = '<missing slot>' if edge['text'] is None else quoted(edge['text'])
                lines.append(f"    n={edge['least_n']}  old[{edge['old']}] = {text}")
            if not slot['candidates']:
                lines.append('    No nonnegative count selects this slot.')
            if slot['split_review'] and slot['status'] != 'copied':
                lines.append('    Also check wording for a split old class.')
    return '\n'.join(lines) + '\n'
