"""Exercise the same standalone PO inputs through the two actual CLIs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def po(src, tgt, flags='c-format'):
    return f'#, {flags}\nmsgid {json.dumps(src)}\nmsgstr {json.dumps(tgt)}\n'.encode()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--msgfmt', default='msgfmt')
    args = parser.parse_args()
    version = subprocess.check_output([args.msgfmt, '--version'], text=True).splitlines()[0]
    cases = [
        ('Git German excerpt', (ROOT/'examples/git-de.po').read_bytes(), 0),
        ('Git-derived type mutation', (ROOT/'examples/git-de.po').read_bytes().replace(b'bitte (%s)', b'bitte (%d)'), 1),
        ('positional reorder', po('%s: %ld', '%2$ld %1$s'), 0),
        ('numbered stars', po('%s %*.*f', '%4$*2$.*3$f %1$s'), 0),
        ('lost precision parameter', po('%*.*f', '%*f'), 1),
        ('mixed numbered and sequential', po('%d %s', '%2$s %d'), 1),
        ('type mismatch', po('%ls', '%s'), 1), ('extra argument', po('%d', '%d %s'), 1),
        ('missing argument', po('%s %zu', '%s'), 1),
        ('integer synonym', po('%u %d', '%x %i'), 0),
        ('literal percent', po('%s 100%%', '100%% %s'), 0),
        ('unflagged prose', po('100% full', '80%', 'no-c-format'), 0),
        ('repeated reference', po('%s', '%1$s %1$s'), 0),
        ('fuzzy skip', po('%s', '%d', 'fuzzy, c-format'), 0),
        ('malformed target', po('%d', 'done %'), 1),
        ('empty translation', po('%s', ''), 0),
        ('PRI max equals uintmax', po('%<PRIuMAX>', '%ju'), 0),
        ('PRI signed decimal synonyms', po('%<PRIdFAST8>', '%<PRIiFAST8>'), 0),
        ('PRI signedness changed', po('%<PRIuMAX>', '%<PRIdMAX>'), 1),
        ('PRI constant field width and reordering', po('%s %08<PRIx32>', '%2$#10<PRIu32> %1$s'), 0),
        ('PRI reordered star width and precision', po('%s %*.*<PRIuLEAST64>', '%4$*2$.*3$<PRIxLEAST64> %1$s'), 0),
        ('PRI word length changed', po('%<PRIu32>', '%<PRIu64>'), 1),
        ('PRI family changed', po('%<PRIuFAST16>', '%<PRIuLEAST16>'), 1),
        ('PRI pointer family not size_t', po('%<PRIuPTR>', '%zu'), 1),
        ('PRI invalid width', po('%<PRIu32>', '%<PRIu128>'), 1),
        ('PRI spurious length modifier', po('%<PRIu32>', '%l<PRIu32>'), 1),
        ('review fixture', (ROOT/'examples/review.po').read_bytes(), 1),
    ]
    print(version)
    print('case | expected | Plural Press | msgfmt --check-format')
    failed = False
    for label, data, expected in cases:
        our = subprocess.run([sys.executable, '-B', ROOT/'plural_press.py', '--json', '-'], input=data, capture_output=True)
        ref = subprocess.run([args.msgfmt, '--check-format', '-o', '/dev/null', '-'], input=data, capture_output=True)
        print(f'{label} | {expected} | {our.returncode} | {ref.returncode}')
        if our.returncode != expected or ref.returncode != expected:
            failed = True
            print(our.stdout.decode(), ref.stderr.decode())
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
