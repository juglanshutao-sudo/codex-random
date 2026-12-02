"""Check this batch's evidence links, project identities and independent-review roster."""
from pathlib import Path
import json
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]

def validate():
    projects = sorted(ROOT.glob('*--a9e47c31--p??/project.json'))
    slots = set()
    researchers = 0
    demand = 0
    for path in projects:
        record = json.loads(path.read_text())
        slot = record['slot']
        if slot in slots or record['batch_id'] != BATCH.name or path.parent.name != record['project_path']:
            raise ValueError(f'{path}: duplicate or mismatched project identity')
        slots.add(slot)
        reviews = record.get('reviews', [])
        independent = {Path(p).stem for p in reviews}
        if len(independent) != len(reviews) or 'review-' + slot.lower() in independent:
            raise ValueError(f'{slot}: non-independent review roster')
        required = 3 if record['research'] else 1
        if len(independent) < required:
            raise ValueError(f'{slot}: missing {required-len(independent)} independent reviews')
        for reference in ['README.md', record['demo'], record['value_evidence'], *reviews]:
            target = path.parent / reference
            if not target.is_file() or not target.stat().st_size:
                raise ValueError(f'{slot}: missing {reference}')
        if record['version'] != 'V3' or not record.get('review_baseline'):
            raise ValueError(f'{slot}: missing reviewed release')
        researchers += int(record['research'])
        demand += int(record['category'] == 'C' and bool(record.get('value_evidence')))
    if slots != {f'P{n:02}' for n in range(1,17)} or researchers < 4 or demand < 4:
        raise ValueError('Batch identity or quota mismatch')
    print(f'{len(slots)} projects; {researchers} research records; {demand} documented practical workflows')

if __name__ == '__main__':
    try:
        validate()
    except (ValueError, KeyError, OSError) as error:
        sys.exit(str(error))
