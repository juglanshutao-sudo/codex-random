"""Evaluate on local gettext translations. Emit only metrics and hashes."""
import argparse
import gettext
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from folio import restore
from model import Detector, digest, documents, ledger, measured, normalized, scored

HISTORICAL = ('git', 'gtk30', 'gimp30')
FRESH = ('binutils', 'inkscape', 'glib20')


def collect(root, packages, used):
    docs, sources = [], {}
    for package in packages:
        catalogs = {}
        for lang in ('fr', 'es'):
            path = root / lang / 'LC_MESSAGES' / (package + '.mo')
            with path.open('rb') as stream:
                catalogs[lang] = gettext.GNUTranslations(stream)
            sources[f'{package}-{lang}'] = sha256(path.read_bytes()).hexdigest()
        # GNUTranslations exposes keyed singular/plural catalog entries via _catalog.
        keys = sorted((k for k in catalogs['fr']._catalog if isinstance(k, str)), key=digest)
        columns = {tag: [] for tag in ('en', 'fr', 'es')}
        for key in keys:
            texts = (key, catalogs['fr'].gettext(key), catalogs['es'].gettext(key))
            if any(not 20 <= len(t) <= 150 or any(c in t for c in '%\n\t\x04<>')
                   or sum(c.isalpha() for c in t) < 14 for t in texts):
                continue
            fingerprints = {digest(normalized(t)) for t in texts}
            if len(fingerprints) != 3 or fingerprints & used:
                continue
            used.update(fingerprints)
            for column, t in zip(columns.values(), texts):
                column.append(t)
            if len(columns['en']) == 20:
                break
        if len(columns['en']) < 20:
            raise ValueError(f'{package} has fewer than 20 eligible aligned entries')
        docs.extend({'id': f'gettext-{package}-{tag}', 'lang': tag, 'passages': texts}
                    for tag, texts in columns.items())
    return docs, sources


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('model', type=Path)
    cli.add_argument('--root', type=Path, default=Path('/usr/share/locale'))
    cli.add_argument('--suite', choices=('historical', 'fresh'), default='historical')
    args = cli.parse_args()
    model, identity = restore(args.model)
    used = set(model['seen']['hashes'])
    docs, sources = collect(args.root, HISTORICAL, used)
    if args.suite == 'fresh':
        challenge = documents(Path(__file__).resolve().parents[1] / 'examples' / 'test.jsonl')
        used.update(ledger(challenge)['hashes'])
        docs, sources = collect(args.root, FRESH, used)
    ledger(docs, model['seen'])
    rows = scored(Detector(model['tables']), docs)
    print(json.dumps({'model': identity, 'catalog_sha256': sources,
                      'result': measured(rows, model['rule'], model['tables'])}, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
