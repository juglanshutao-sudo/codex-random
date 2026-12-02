"""Check a supplied TeX Live French source PO in memory and through the CLI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from po_catalog import parse


def ledger(baseline, candidate, expected_exit):
    run = subprocess.run([sys.executable, '-B', str(ROOT/'po_delta.py'), str(baseline),
                          str(candidate), '--json'], capture_output=True, text=True)
    if run.returncode != expected_exit:
        raise RuntimeError(f'exit {run.returncode}: {run.stderr}')
    return json.loads(run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fr_po', type=Path)
    args = parser.parse_args()
    source = args.fr_po.read_bytes()
    text = source.decode('utf-8')
    catalog = parse(text)
    key = (None,'None')
    entry = catalog.entries[key]
    if 'fuzzy' in entry.flags or not entry.forms[0]:
        raise ValueError('source revision must provide an approved translation for None')
    control = ledger(args.fr_po,args.fr_po,0)
    lines = text.splitlines(keepends=True)
    lines.insert(entry.line-1,'#, fuzzy\n')
    with TemporaryDirectory() as tmp:
        changed = Path(tmp)/'changed.po'
        changed.write_text(''.join(lines),encoding='utf-8')
        result = ledger(args.fr_po,changed,1)
    introduced = [e for e in result['events'] if e['state']=='introduced']
    if len(introduced)!=1 or introduced[0]['msgid']!=key[1] or introduced[0]['issue']['code']!='fuzzy':
        raise RuntimeError('mutation did not cause exactly the expected regression')
    print(json.dumps({'source_sha256':sha256(source).hexdigest(), 'locale':catalog.language,
                      'keys':len(catalog.entries), 'self_comparison':control['counts'],
                      'mutation':'insert fuzzy flag before active msgid None in a temporary copy',
                      'baseline_translated':result['baseline']['translated'],
                      'candidate_translated':result['candidate']['translated'],
                      'mutation_counts':result['counts'], 'mutation_exit':1},indent=2))


if __name__ == '__main__':
    main()
