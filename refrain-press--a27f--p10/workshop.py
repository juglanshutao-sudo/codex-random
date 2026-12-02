"""Round-trip reading proofs for an ordinary UTF-8 text editor."""
from copy import deepcopy
import hashlib
import json

import manuscript as m

COLUMNS = 'position\tsource\taction\treading\treason'


def stamp(book):
    payload=json.dumps(book,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    return '# Refrain Press workshop 1 / '+hashlib.sha256(payload).hexdigest()


def proof(book):
    parts=[stamp(book), '# '+book['title'],
           '# Keep position and source. Edit action, reading and reason with TAB separators.',
           '# keep = no edits / source = edit mother / variant = this position (reason required)',
           '# rejoin = discard its local variant (leave reading unchanged).', COLUMNS]
    for row in m.occurrences(book):
        parts.append('\t'.join([row['position'],row['source'],'keep',row['text'],'']))
    return '\n'.join(parts)+'\n'


def collect(book, text):
    all_rows=text.splitlines()
    if not all_rows or all_rows[0]!=stamp(book):
        raise ValueError('stale or unrelated proof; export a fresh proof from this manuscript')
    lines=[s for s in all_rows[1:] if s and not s.startswith('#')]
    if not lines or lines[0]!=COLUMNS:
        raise ValueError('missing workshop columns; keep tab separators')
    originals={r['position']:r for r in m.occurrences(book)}
    changes={}
    for row in lines[1:]:
        fields=row.split('\t')
        if len(fields)==4:
            fields.append('')  # Editors often trim a final empty TSV cell.
        if len(fields)!=5:
            raise ValueError('each proof row needs position, source, action, reading and optional reason')
        pos,source,action,reading,reason=fields
        if pos not in originals or source != originals[pos]['source'] or pos in changes:
            raise ValueError(f'unknown, repeated or misidentified position {pos}')
        changes[pos]=(action,reading,reason)
    if changes.keys()!=originals.keys():
        raise ValueError('proof positions incomplete; keep every row')
    return originals,changes


def collate(book, text):
    originals, changes = collect(book,text)
    result=deepcopy(book)
    edits={}
    for pos,(action,reading,reason) in changes.items():
        original=originals[pos]
        source=original['source']
        if action in ('keep','rejoin'):
            if reading!=original['text'] or reason:
                raise ValueError(f'{pos}: {action} needs original reading and an empty reason')
            if action=='rejoin':
                if original['variant'] is None:
                    raise ValueError(f'{pos} has no local variant to rejoin')
                del result['variants'][pos]
        elif action=='source':
            m.line(reading,pos)
            if reason:
                raise ValueError(f'{pos}: only a variant takes a reason')
            if source in edits and edits[source][1]!=reading:
                raise ValueError(f'{source}: conflicting source edits at {edits[source][0]} and {pos}')
            edits[source]=(pos,reading)
        elif action=='variant':
            m.vary(result,pos,reading,reason)
        else:
            raise ValueError(f'{pos}: unknown action {action!r}')
    for source,(_,reading) in edits.items():
        m.revise(result,source,reading)
    m.validate(result)
    return result


def compare(book,result):
    after={r['position']:r for r in m.occurrences(result)}
    lines=[]
    for old in m.occurrences(book):
        pos=old['position']
        new=after[pos]
        if old==new:
            continue
        lines.append(f"{pos}  {old['source']}")
        if old['text']!=new['text']:
            lines.extend(['  − '+old['text'],'  + '+new['text']])
        elif new['variant']:
            lines.append('  pinned · '+new['text'])
        if old['mother']!=new['mother'] and new['variant']:
            lines.append('  mother now · '+new['mother'])
        if old['variant']!=new['variant']:
            lines.append('  local · '+new['variant']['why'] if new['variant'] else '  rejoined mother')
        if old['locked']!=new['locked']:
            lines.append('  mother locked for reseeding')
    return '\n'.join(lines) if lines else 'No changes.'
