#!/usr/bin/env python3
"""Run checks against a separately supplied, SHA-pinned Moodle 4.5 fixture."""
import argparse
from decimal import Decimal
import hashlib
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import audit, read_package
from gift import BankError, read_bank
from package import write_bank


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--write-supported', type=Path,
                        help='write the four verified source items for a local player test')
    args = parser.parse_args()
    if args.write_supported and args.write_supported.resolve() == args.fixture.resolve():
        parser.error('use a separate output for the supported subset')
    raw = args.fixture.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == 'ace35246c0f563bfdf9926d2e14a226fcb8fc520a5c76e75ba31497636c08887'
    blocks = raw.decode().strip().split('\n\n')
    supported = [p for p in blocks if any(k in p for k in ['::Q2::', '::colours::', '::2-08 TSL::'])]
    assert len(supported) == 4
    full = '\n\n'.join(supported)
    with TemporaryDirectory() as tmp:
        bank = Path(tmp) / 'upstream.zip'
        questions = read_bank(full)
        write_bank(bank, questions)
        items = [item for _, item in read_package(bank)]
        count = audit(questions, bank, io.StringIO())
        # Hand-coded Moodle scores by binary mask, ordered as in the original
        # fixture. Single-choice vectors below are blank, first, second, etc.
        expected = [
            ('single', [0,1,0,0]),
            ('multiple', [0,.5,0,0,.5,1,0,0,0,0,0,0,0,0,0,0]),
            ('single', [0,1,0]), ('single', [0,1,0]),
        ]
        for item, (card, scores) in zip(items, expected):
            assert item.cardinality == card
            keys = list(item.labels)
            selections = ([()] + [(k,) for k in keys] if card == 'single' else
                          [tuple(k for i,k in enumerate(keys) if mask & (1<<i)) for mask in range(1<<len(keys))])
            assert [item.evaluate(s)[0] for s in selections] == [Decimal(str(x)) for x in scores]
        assert list(items[0].labels.values()) == ['yellow', 'red', 'blue']
        assert items[0].evaluate(('C2',))[1] == ["wrong, it's yellow"]
        assert items[1].correct == ['C1','C3']
        assert items[2].title == items[3].title and items[2].key != items[3].key
        print(f'4 Moodle 4.5 source items, {count} responses match hand-scored tables; feedback and duplicate titles checked')
    failures = []
    for block in blocks:
        if block not in supported:
            try:
                read_bank(block)
            except BankError as exc:
                failures.append(str(exc))
            else:
                raise AssertionError('unexpectedly accepted unsupported upstream input')
    print(f'{len(failures)} other upstream blocks explicitly rejected')
    for err in failures:
        print(' ', err)
    if args.write_supported:
        args.write_supported.write_text(full + '\n', encoding='utf-8')
        print('Wrote supported fixture subset to', args.write_supported)


if __name__ == '__main__':
    main()
