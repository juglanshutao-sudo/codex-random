"""Verify page-counter identity and reconstruct the 39 verse lines from A5 print coordinates."""
import argparse
import json
from pathlib import Path
import re
import fitz

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('pdf', type=Path)
p.add_argument('baseline', type=Path)
args = p.parse_args()
fields = json.loads(args.baseline.read_text(encoding='utf-8'))['fields']
# Slot keys come from the form; JSON object member order is immaterial.
keys = [f'{s}.{n}' for s in ('I','II','III','IV','V','VI','VII')
        for n in range(1, 4 if s == 'VII' else 7)]
chunks, seen = {}, []
with fitz.open(args.pdf) as doc:
    bad = []
    for n, pg in enumerate(doc,1):
        folios = re.findall(r'^\s*(\d+ / \d+)\s*$', pg.get_text(), re.M)
        expected = f'{n} / {len(doc)}'
        print(f'physical page {n}: found {folios}, expected {expected}')
        if folios != [expected]:
            bad.append(n)
    if bad:
        raise SystemExit('folio mismatch at physical pages ' + ', '.join(map(str,bad)))
    # Use actual text objects and their printed positions, not the HTML source.
    current = None
    for pg in doc:
        page_slots = []
        spans = [span for block in pg.get_text('dict')['blocks']
                 for row in block.get('lines', []) for span in row['spans']]
        # The small marginal label and the verse start share a line; their font
        # ascenders differ by <1 pt. Read the left-hand label first.
        def reading_order(span):
            x, y = span['bbox'][:2]
            is_label = span['text'].strip() in keys and span['size'] < 8
            return (y - (2 if is_label else 0), x)
        for span in sorted(spans, key=reading_order):
            value = span['text'].strip()
            if value in keys and span['size'] < 8:
                current = value
                seen.append(current)
                page_slots.append(current)
                chunks[current] = []
            elif current and 10.8 < span['size'] < 11.2 and 'Italic' not in span['font']:
                chunks[current].append(value)
        print(f'page {pg.number+1} starts at {page_slots[0] if page_slots else "continued verse"}'
              f' and ends at {current}')
    assert seen == keys, ('slot order', seen)
    for k in keys:
        assert ' '.join(chunks[k]).split() == fields[k].split(), (k, chunks[k], fields[k])
    print(f'{len(doc)} numbered paper pages; 39/39 tagged lines, in order, including all wrapped text.')
