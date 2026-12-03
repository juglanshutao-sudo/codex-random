import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SVG = '<svg xmlns="http://www.w3.org/2000/svg"><rect width="4" height="8"/></svg>'
PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jJXkAAAAASUVORK5CYII='


def command(*args):
    return subprocess.run([sys.executable, str(ROOT/'export.py'), *map(str, args)],
                          capture_output=True, text=True)


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob('*') if p.is_file()}


def cell(source, attachments=None):
    return dict(cell_type='markdown', metadata={}, source=source, attachments=attachments or {})


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.src = self.home/'lecture.ipynb'
        self.dest = self.home/'publication'

    def write(self, *cells):
        self.src.write_text(json.dumps(dict(nbformat=4, nbformat_minor=4, metadata={}, cells=cells)))

    def run_export(self, *args, code=0):
        result = command(self.src, self.dest, *args)
        self.assertEqual(code, result.returncode, result)
        return result

    def manifest(self):
        return json.loads((self.dest/'manifest.json').read_text())

    def test_delivery_matches_archived_demo_and_preserves_source(self):
        self.src.write_bytes((ROOT/'examples/cooling.ipynb').read_bytes())
        before = self.src.read_bytes()
        self.run_export()
        self.assertEqual(before, self.src.read_bytes())
        self.assertEqual(snapshot(self.dest), snapshot(ROOT/'demo/lesson'))
        refs = self.manifest()['references']
        self.assertEqual(refs[0]['key'], refs[1]['key'])
        self.assertNotEqual(refs[0]['path'], refs[1]['path'])
        self.assertEqual(refs[0]['path'], refs[2]['path'])
        self.assertEqual(self.manifest()['unused_attachments'][0]['key'], 'unused-sketch.svg')

    def test_selected_range_and_use_of_original_positions(self):
        self.src.write_bytes((ROOT/'examples/cooling.ipynb').read_bytes())
        self.run_export('--cells', '4,2-3,2')
        self.assertEqual([2,3,4], [c['number'] for c in self.manifest()['cells']])

    def test_only_rendered_images_are_rewritten(self):
        self.write(cell(r"""![direct](attachment:local) ![full][pic] ![pic][] ![pic]
![wrap
alt][pic]

[pic]: attachment:local "title"

`![example](attachment:code)` and \![literal](attachment:escaped)

~~~md
![fence](attachment:fence)
~~~

    ![indented](attachment:indent)

$![math](attachment:math)$ ![web](https://example.org/logo.png) [manual][pic]

<img src="attachment:html">
""", {'local':{'image/svg+xml':SVG}}))
        self.run_export(code=1)
        m = self.manifest()
        self.assertEqual([r['key'] for r in m['references']], ['local'] * 5)
        self.assertEqual([row['kind'] for row in m['warnings']],
                         ['ordinary-link', 'ordinary-link', 'html-image'])
        md = (self.dest/'book.md').read_text()
        for literal in ['attachment:code','attachment:fence','attachment:indent','attachment:math',
                        'https://example.org/logo.png','attachment:html','attachment:escaped']:
            self.assertIn(literal, md)

    def test_missing_never_borrows_across_cells(self):
        self.write(cell('![x](attachment:same)', {'same':{'image/svg+xml':SVG}}),
                   cell('![x](attachment:same)'))
        self.run_export(code=1)
        row = self.manifest()['references'][1]
        self.assertEqual((row['cell'], row['key'], row['status']), (2, 'same', 'missing'))
        self.assertIn('attachment:same', (self.dest/'book.md').read_text())

    def test_priority_text_svg_and_png(self):
        rich = {'image/png':PNG,'image/svg+xml':[SVG[:20],SVG[20:]]}
        self.write(cell('![x](attachment:a%20b)', {'a b':rich}),
                   dict(cell_type='code', metadata={}, source='raise Exception("must not run")', outputs=[
                       dict(output_type='display_data', data=rich),
                       dict(output_type='display_data', data={'text/plain':['already',' computed']})]))
        self.run_export('--prefer', 'image/png,image/svg+xml')
        refs = self.manifest()['references']
        self.assertEqual(refs[0]['key'], 'a b')
        self.assertEqual(refs[0]['path'], refs[1]['path'])
        self.assertEqual(refs[1]['origin'], 'output')
        self.assertEqual((self.dest/refs[0]['path']).read_bytes(), base64.b64decode(PNG))
        self.assertIn('already computed', (self.dest/'book.md').read_text())

    def test_bad_base64_unknown_mime_and_signature_reported(self):
        self.write(cell('![a](attachment:x) ![b](attachment:y) ![c](attachment:z)',
                        {'x':{'image/png':'%%%%'}, 'y':{'text/plain':'no image'},
                         'z':{'image/png':base64.b64encode(b'JPEG?').decode()}}))
        self.run_export(code=1)
        self.assertEqual([r['status'] for r in self.manifest()['references']],
                         ['invalid-payload','unsupported-mime','invalid-payload'])
        self.assertEqual(list((self.dest/'images').iterdir()), [])

    def test_base64_svg_stored_byte_for_byte_even_for_path_like_key(self):
        svg = ('\ufeff' + SVG + '\r\n').encode()
        data = base64.b64encode(svg).decode()
        self.write(cell('![i](attachment:../escape.svg)', {'../escape.svg':{'image/svg+xml':data}}))
        self.run_export()
        row, = self.manifest()['references']
        self.assertEqual(row['sha256'], hashlib.sha256(svg).hexdigest())
        self.assertEqual((self.dest/row['path']).read_bytes(), svg)
        self.assertFalse((self.home/'escape.svg').exists())

    def test_literal_and_encoded_percent_keys(self):
        self.write(cell('![literal](attachment:a%20b) ![space](<attachment:a b>)',
                        {'a%20b':{'image/svg+xml':SVG}, 'a b':{'image/png':PNG}}))
        self.run_export()
        self.assertEqual([r['key'] for r in self.manifest()['references']], ['a%20b','a b'])

    def test_malformed_final_cell_rolls_back_complete_stage(self):
        self.write(cell('![x](attachment:p)', {'p':{'image/png':PNG}}), cell([42]))
        result = self.run_export(code=2)
        self.assertIn('cell 2 source', result.stderr)
        self.assertEqual(list(self.home.iterdir()), [self.src])

    def test_invalid_json_version_selection_or_preference_publish_nothing(self):
        self.src.write_text('{')
        self.run_export(code=2)
        self.src.write_text('{"nbformat":4,"nbformat":3}')
        self.assertIn('duplicate', self.run_export(code=2).stderr)
        self.src.write_text('{"nbformat":3}')
        self.assertIn('nbformat', self.run_export(code=2).stderr)
        self.write(cell('ok'))
        for options in [('--cells','3'),('--cells','1-0'),('--prefer',''),('--prefer','nope')]:
            self.run_export(*options, code=2)
        self.assertFalse(self.dest.exists())

    def test_existing_directory_and_symlink_are_preserved(self):
        self.write(cell('ok'))
        self.dest.mkdir()
        (self.dest/'marker').write_bytes(b'unchanged')
        self.run_export(code=2)
        self.assertEqual(snapshot(self.dest), {Path('marker'): b'unchanged'})
        link = self.home/'link'
        link.symlink_to(self.home/'absent')
        self.assertEqual(command(self.src, link).returncode, 2)
        self.assertTrue(link.is_symlink())

    def test_concurrent_publish_has_one_winner(self):
        self.write(cell('ok'))
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: command(self.src, self.dest), range(4)))
        self.assertEqual(sorted(r.returncode for r in results), [0,2,2,2])
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ['lecture.ipynb','publication'])

    def test_verifier_detects_tampered_payload(self):
        self.write(cell('![x](attachment:x)',{'x':{'image/svg+xml':SVG}}))
        self.run_export()
        row, = self.manifest()['references']
        (self.dest/row['path']).write_text('different bytes')
        check = subprocess.run([sys.executable, str(ROOT/'checks/check_package.py'),
                                str(self.dest), str(self.src)], capture_output=True, text=True)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn('image mismatch', check.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
