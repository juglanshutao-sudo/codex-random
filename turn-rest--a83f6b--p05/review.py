"""Locate sounding notes and compare revision audits without guessing alignment."""
from collections import defaultdict
from xml.etree import ElementTree as ET

from score import ScoreError


def note_limits(notes, edges):
    """At each edge identify the last/next notes, including overlapping voices."""
    attacks = defaultdict(list)
    releases = defaultdict(list)
    for index, (start, stop, anchor) in enumerate(notes):
        attacks[start].append(index)
        releases[stop].append(index)
    starts = sorted(attacks)
    stops = sorted(releases)
    on = off = 0
    active = set()
    results = {}
    for visit, _, _, now, left, right in edges:
        while on < len(starts) and starts[on] <= now:
            active.update(attacks[starts[on]])
            on += 1
        while off < len(stops) and stops[off] < now:
            active.difference_update(releases[stops[off]])
            off += 1
        before = releases[left] if left < now else [i for i in active if notes[i][0] < now]
        after = attacks[right] if right > now else [i for i in active if notes[i][1] > now]
        results[visit+1] = {
            'before': [notes[i][2] for i in sorted(before)],
            'after': [notes[i][2] for i in sorted(after)],
        }
    return results


def fingerprint(root, part_id):
    """Compare selected part XML after removing print directives and formatting."""
    part = next((p for p in root.findall('part') if p.get('id') == part_id), None)
    if part is None:
        raise ScoreError('different or missing part ID in revision')
    # Build from a private copy so the parsed layout remains available to the audit.
    clone = ET.fromstring(ET.tostring(part))
    for measure in clone.findall('measure'):
        for tag in measure.findall('print'):
            measure.remove(tag)
    return ET.canonicalize(ET.tostring(clone), strip_text=True)


def compare(old, new):
    if old['layout'] != 'explicit' or new['layout'] != 'explicit':
        raise ScoreError('both editions need explicit pagination for comparison')
    keys = ('direction','from_page','to_page','leaves','shared_turns','result')
    def by_visit(report):
        return {t['visit']:{k:t[k] for k in keys} for t in report['turns']}
    before = by_visit(old)
    after = by_visit(new)
    changes = [dict(visit=v,before=before.get(v),after=after.get(v))
               for v in sorted(before.keys()|after.keys()) if before.get(v)!=after.get(v)]
    flags = lambda turns: sum(t['result']!='window' for t in turns.values())
    return dict(flags_before=flags(before),flags_after=flags(after),changes=changes)
