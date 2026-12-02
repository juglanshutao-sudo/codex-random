"""Compare source completeness and unchanged slot text with certified migration."""
import gettext
import io
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from vendor import polib

samples = root / 'samples'
source = polib.pofile(str(samples / 'polish.po'))
before = gettext.GNUTranslations(io.BytesIO(source.to_binary()))
source.metadata['Plural-Forms'] = (samples / 'polish-new.txt').read_text().strip()
same_slots = gettext.GNUTranslations(io.BytesIO(source.to_binary()))
report = json.loads((samples / 'polish-upgrade/review.json').read_text())
for item, migration in zip(source, report['entries'], strict=True):
    complete = not item.fuzzy and all(item.msgstr_plural.get(i) for i in range(3))
    changed = []
    for n in range(200):
        key = item.msgctxt, item.msgid, item.msgid_plural, n
        if before.npgettext(*key) != same_slots.npgettext(*key):
            changed.append(n)
    print(f'{item.msgctxt}: complete={complete}, header-only string changes for n=0..199: {changed}')
    print('  certified slot decisions', [(s['new'], s['status'], s['split_review']) for s in migration['slots']])
