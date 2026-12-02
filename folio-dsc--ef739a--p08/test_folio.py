import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
HEADER = b'%!PS-Adobe-3.0\n'


def run(raw, code=0):
    proc = subprocess.run([sys.executable, str(ROOT / 'folio_dsc.py'), '--json', '-'],
                          input=raw, capture_output=True)
    if proc.returncode != code:
        raise AssertionError((proc.returncode, proc.stderr, proc.stdout))
    return json.loads(proc.stdout)


class IndexTest(unittest.TestCase):
    def test_shipped_pages_and_mutated_fixture(self):
        for name in ('plates.ps', 'marked.ps'):
            raw = (ROOT / 'examples' / name).read_bytes()
            r = run(raw)
            self.assertEqual(r['declared_pages'], 3)
            self.assertEqual([p['start'] for p in r['pages']],
                             [raw.index(f'%%Page: {name} {n}\n'.encode())
                              for n, name in enumerate(('cover', 'proof', 'final'), 1)])
            self.assertEqual([p['end'] for p in r['pages']], [r['pages'][1]['start'], r['pages'][2]['start'], raw.rindex(b'%%Trailer')])
            self.assertEqual(len(r['blocks']), 2 if name == 'marked.ps' else 0)

    def test_eol_label_and_exact_offsets(self):
        for eol in (b'\n', b'\r', b'\r\n'):
            label = br'(Cover (A)\))'
            raw = eol.join([HEADER.strip(), b'%%Pages: 1', b'%%Page: '+label+b' 1', b'showpage', b'%%EOF'])
            row = run(raw)['pages'][0]
            self.assertEqual(row['label'].encode(), label)
            self.assertEqual(raw[row['start']:row['end']], b'%%Page: '+label+b' 1'+eol+b'showpage'+eol)

    def test_opaque_binary_and_nested_closers(self):
        payload = b'\0\xff\r%%EOF\r%%EndDocument\r%%Page: false 9'
        raw = (HEADER + b'%%Pages: 1\n%%BeginDocument: x\n%%BeginResource: font y\n' +
               f'%%BeginData: {len(payload)} Binary Bytes\n'.encode() + payload + b'\n%%EndData\n' +
               b'%%EndResource\n%%EndDocument\n%%Page: real 1\n%%EOF\n')
        report = run(raw)
        block = report['blocks'][0]
        self.assertEqual(raw[block['payload_start']:block['payload_end']], payload)
        self.assertEqual([p['label'] for p in report['pages']], ['real'])

    def test_nested_stray_closers_have_offsets(self):
        for closer in (b'%%EndData', b'%%EndBinary'):
            raw = HEADER + b'%%Pages: 0\n%%BeginDocument: embedded\n' + closer + b'\n%%EndDocument\n%%EOF\n'
            issue = run(raw, 2)['diagnostics'][0]
            self.assertEqual((issue['code'], issue['offset']), ('unexpected-data-end', raw.index(closer)))

    def test_partial_and_impossible_blocks(self):
        base = HEADER + b'%%Pages: 1\n%%Page: real 1\n'
        for broken, code in [(b'%%BeginData: 42 ASCII Lines\nfoo\n', 'truncated-data'),
                             (b'%%BeginBinary: 145\nabc\n', 'truncated-data'),
                             (b'%%BeginBinary: 2\nabc\n%%EndBinary\n','bad-data-end'),
                             (b'%%BeginData: bogus\n','bad-count'),
                             (b'%%BeginDocument: missing\n%%EOF\n','unclosed-scope'),
                             (b'%%EndFile\n', 'scope-mismatch')]:
            r = run(base + broken, 2)
            self.assertEqual(r['diagnostics'][0]['code'], code)
            self.assertFalse(r['complete'])
            self.assertIsNone(r['pages'][-1]['end'])

    def test_deferred_count_ordinals_and_eof(self):
        r = run(HEADER+b'%%Pages: (atend)\n%%Page: ix 2\n%%Trailer\n%%Pages: 4\n%%EOF\n%%Page: more 5\n', 1)
        self.assertEqual(r['declared_pages'], 4)
        self.assertEqual([p['label'] for p in r['pages']], ['ix'])
        self.assertEqual({d['code'] for d in r['diagnostics']}, {'trailing-content','ordinal-mismatch','count-mismatch'})
        r = run(HEADER+b'%%Pages: (atend)\n%%Page: ix 1\n%%EOF\n', 1)
        self.assertEqual(r['diagnostics'][0]['code'], 'unresolved-atend')

    def test_header_scope_and_malformed_page(self):
        raw = HEADER + b'%%Pages: 1\n%%EndComments\n%%Pages: 2\n%%Page: (unfinished 7\n%%EOF\n'
        r = run(raw, 1)
        self.assertEqual([x['code'] for x in r['diagnostics']], ['misplaced-pages', 'malformed-page'])
        self.assertEqual(r['declared_pages'], 1)
        self.assertIsNone(r['pages'][0]['label'])

    def test_invalid_file_and_zero_page_job(self):
        self.assertEqual(run(b'not-postscript', 2)['diagnostics'][0]['code'], 'invalid-header')
        self.assertEqual(run(HEADER + b'%%Pages: 0\n%%EOF\n')['pages'], [])


if __name__ == '__main__':
    unittest.main()
