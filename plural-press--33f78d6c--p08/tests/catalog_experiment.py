"""Run two CLIs against a macro-family matrix and an optional pinned Git PO."""
import argparse
import gettext
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GIT_DIGEST = '51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297'
HEADER = ('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n'
          '"Language: de\\n"\n"Plural-Forms: nplurals=2; plural=(n != 1);\\n"\n')


def verify(data, msgfmt, mo, expected, editorial=False):
    options = ['--keep-singular-arguments'] if editorial else []
    pp = subprocess.run([sys.executable, '-B', ROOT/'plural_press.py', '--json', *options, '-'],
                        input=data, capture_output=True)
    gnu = subprocess.run([msgfmt, '--check-format', '-o', mo, '-'], input=data, capture_output=True,
                         env={**os.environ, 'LC_ALL': 'C'})
    if (pp.returncode, gnu.returncode) != expected:
        raise AssertionError((expected, pp.returncode, gnu.returncode, pp.stdout[:700], gnu.stderr[:700]))
    return json.loads(pp.stdout)['files'][0], gnu.stderr.decode()


def matrix():
    sizes = [family + str(n) for family in ['', 'FAST', 'LEAST'] for n in [8, 16, 32, 64]] + ['MAX', 'PTR']
    valid, damaged = [HEADER], [HEADER]
    injected = set()
    for group in range(32):
        for size in sizes:
            for conv in 'diouxX':
                ctx = f'panel-{group}-{conv}-{size}'
                source = f'Record %s: %*.*<PRI{conv}{size}> %%'
                translation = f'Wert %4$*2$.*3$<PRI{conv}{size}> %% aus %1$s'
                prefix = f'\n#, c-format\nmsgctxt "{ctx}"\nmsgid "{source}"\nmsgstr "'
                valid.append(prefix + translation + '"\n')
                if len(valid) % 19 == 0:
                    opposite = 'u' if conv in 'di' else 'd'
                    translation = translation.replace('<PRI' + conv, '<PRI' + opposite)
                    injected.add(ctx)
                damaged.append(prefix + translation + '"\n')
    return ''.join(valid).encode(), ''.join(damaged).encode(), injected


def experiment(args):
    result = {'gnu': subprocess.check_output([args.msgfmt, '--version'], text=True).splitlines()[0],
              'python': sys.version.split()[0]}
    with tempfile.TemporaryDirectory() as directory:
        mo = Path(directory)/'validated.mo'
        good, bad, injected = matrix()
        full, _ = verify(good, args.msgfmt, mo, (0, 0))
        damaged, messages = verify(bad, args.msgfmt, mo, (1, 1))
        found = damaged['diagnostics']
        assert {d['context'] for d in found} == injected
        assert len(found) == len(injected) and all(d['code'] == 'type' and d['argument'] == 4 for d in found)
        lines = bad.decode().splitlines()
        assert all(lines[d['line']-1].startswith('msgstr') and lines[d['source_line']-1].startswith('msgid') for d in found)
        gnu_mismatches = messages.count('for argument 4 are not the same')
        assert gnu_mismatches == len(injected), messages[:700]
        result['matrix'] = {'entries': full['stats']['checked'], 'distinct_macros': 84,
                            'mutated_translations': len(injected), 'identified_by_context': len(found),
                            'gnu_argument_4_findings': gnu_mismatches, 'clean_exit_pair': [0, 0],
                            'mutated_exit_pair': [1,1]}
        content = (ROOT/'examples/singular-content.po').read_bytes()
        verify(content, args.msgfmt, mo, (0,0))
        editorial, _ = verify(content, args.msgfmt, mo, (1,0), editorial=True)
        issue, = editorial['diagnostics']
        assert (issue['context'], issue['argument']) == ('operator-panel', 1)
        verify(content.replace(b'"Ein Auftrag"', '"Ein Auftrag für %s"'.encode()), args.msgfmt, mo, (0,0), editorial=True)
        result['content_review'] = {'default_and_gnu': [0,0], 'editorial_and_gnu': [1,0],
                                    'diagnostic': issue, 'repaired_editorial_and_gnu': [0,0]}
        if args.git_catalog:
            data = args.git_catalog.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != GIT_DIGEST:
                raise ValueError('Expected the pinned upstream Git v2.49.0 de.po')
            full, _ = verify(data, args.msgfmt, mo, (0,0))
            with mo.open('rb') as handle:
                translation = gettext.GNUTranslations(handle)
            value = translation.gettext('Huh (%s)?')
            plural = translation.ngettext('updated %d path\n', 'updated %d paths\n', 2)
            assert value == 'Wie bitte (%s)?' and plural == '%d Pfade aktualisiert\n'
            original = b'msgstr "Timestamp zu gro\xc3\x9f f\xc3\xbcr dieses System: %<PRIuMAX>"'
            assert data.count(original) == 1
            bad = data.replace(original, original.replace(b'PRIuMAX', b'PRIdMAX'))
            changed, messages = verify(bad, args.msgfmt, mo, (1,1))
            d, = changed['diagnostics']
            assert d['line'] == 1377 and d['source_line'] == 1376 and d['argument'] == 1
            result['git'] = {'sha256': digest, 'stats': full['stats'], 'clean_exit_pair': [0,0],
                             'compiled_mo_lookups': [value, plural], 'mutated_exit_pair': [1,1],
                             'mutation': d, 'gnu_mutation_output': messages.strip()}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msgfmt', default='msgfmt')
    parser.add_argument('--git-catalog', type=Path, help='Git v2.49.0 po/de.po (verified SHA-256)')
    print(json.dumps(experiment(parser.parse_args()), ensure_ascii=False, indent=2))
