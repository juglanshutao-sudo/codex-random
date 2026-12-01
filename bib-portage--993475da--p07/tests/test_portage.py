import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'bibportage.py'

class ExportTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def put(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode())
        return p

    def export(self, aux=r'\citation{x}', bib='', options=()):
        self.put('paper.aux', aux + '\n')
        self.put('master.bib', bib)
        return subprocess.run([sys.executable, CLI, 'paper.aux', '--bib', 'master.bib',
                               '-o', 'bundle', *options], cwd=self.root, capture_output=True, text=True)

    def bundle(self):
        return (self.root/'bundle/references.bib').read_bytes()

    def test_closure_verbatim_and_provenance(self):
        self.put('chap/a.aux', '\\citation{x}\n')
        parts = ['@STRING( A = "field" )', '@string{V=A # { season}}',
                 '@preamble{"prefix-" # A}', '@misc(x,\r\n title={a {nested} "literal" @}, crossref="p")',
                 '@misc{P,title=V}']
        p = self.export(r'\@input{chap/a.aux}', '\r\n'.join(parts + ['@misc{z,title="skip"}']))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.bundle(), ('\n\n'.join(parts)+'\n').encode())
        report = json.loads((self.root/'bundle/sources.json').read_text())
        for rec in report['records']:
            start, end = rec['bytes']
            chunk = (self.root/'master.bib').read_bytes()[start:end]
            self.assertEqual(hashlib.sha256(chunk).hexdigest(), rec['sha256'])
        self.assertEqual([c['key'] for c in report['citations']], ['x'])

    def test_redefinitions_bound_at_use(self):
        bib = '@string{f="one"}\n@misc{x,title=f}\n@string{f="two"}\n@misc{y,title=f}'
        p = self.export(r'\citation{x,y}', bib)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b'one', self.bundle())
        self.assertIn(b'two', self.bundle())
        self.assertLess(self.bundle().index(b'@misc{x'), self.bundle().index(b'two'))

    def test_ambiguous_database_keys(self):
        p = self.export(bib='@misc{x,title="A"}\n@misc{X,title="B"}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('duplicate', p.stderr)

    def test_wildcard(self):
        p = self.export(r'\citation{*}', '@misc{x,title={alpha}}\n@misc{y,title="beta"}')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b'@misc{y', self.bundle())

    def test_missing_crossref(self):
        p = self.export(bib='@misc{x,title={nested {item}},crossref="unknown"}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('unknown', p.stderr)
        self.assertFalse((self.root/'bundle').exists())

    def test_cycle(self):
        p = self.export(bib='@misc{x,crossref="y"}\n@misc{y,crossref="x"}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('x -> y -> x', p.stderr)

    def test_syntax_error(self):
        p = self.export(bib='@misc{x,title="incomplete}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('master.bib:1', p.stderr)

    def test_undefined_macro(self):
        p = self.export(bib='@misc{x,title=unknown}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('unknown', p.stderr)

    def test_existing_bundle_survives(self):
        self.put('bundle/results', 'old run')
        p = self.export(bib='@misc{x,title="ok"}')
        self.assertEqual(p.returncode, 2)
        self.assertEqual((self.root/'bundle/results').read_text(), 'old run')
        self.assertFalse((self.root/'bundle/references.bib').exists())

    def test_aux_cycle(self):
        self.put('child.aux', '\\@input{paper.aux}\n')
        p = self.export(r'\@input{child.aux}', '')
        self.assertEqual(p.returncode, 2)
        self.assertIn('cycle', p.stderr)

    def test_parent_order_repair(self):
        p = self.export(bib='@misc{p,title="parent"}\n@misc{x,title="child",crossref="p"}')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertLess(self.bundle().index(b'@misc{x'), self.bundle().index(b'@misc{p'))

    def test_deep_strings_and_external_style(self):
        strings = ['@string{a0=mar}']
        strings.extend(f'@string{{a{i}=a{i-1} # "z"}}' for i in range(1, 1200))
        strings.append('@misc{x,title=a1199}')
        p = self.export(bib='\n'.join(strings))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b'a1199', self.bundle())

    def test_case_and_punctuation_in_key(self):
        p = self.export(r'\citation{X(one)}', '@misc{x(one),title={A}}')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b'x(one)', self.bundle())

    def test_missing_direct_citation(self):
        p = self.export(bib='@misc{other,title="x"}')
        self.assertEqual(p.returncode, 2)
        self.assertIn("missing cited entry 'x'", p.stderr)

    def test_self_referential_string(self):
        p = self.export(bib='@string{a="x"}\n@string{a=a # "y"}\n@misc{x,title=a}')
        self.assertEqual(p.returncode, 2)
        self.assertIn('string cycle', p.stderr)

    def test_style_macro_and_quoted_nested_braces(self):
        self.put('special.bst', 'MACRO {press} {"Tidal Press"}\nREAD\n')
        bib = r'@misc{x,title="A {nested "quote"}",publisher=press}'
        p = self.export(aux='\\citation{x}\n\\bibstyle{special}', bib=bib)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b'publisher=press', self.bundle())
        manifest = json.loads((self.root/'bundle/sources.json').read_text())
        self.assertEqual(manifest['style']['abbreviations_used'], ['press'])

    def test_reordered_parent_would_change_macro_meaning(self):
        bib = '\n'.join(('@string{m="one"}', '@misc{p,title=m}', '@string{m="two"}',
                         '@misc{x,title=m,crossref="p"}'))
        p = self.export(bib=bib)
        self.assertEqual(p.returncode, 2)
        self.assertIn('preserving string redefinitions', p.stderr)

    def test_bibtex_command_whitespace(self):
        records = ['@ string{v="Chapter"}', '@\npreamble{"Header"}',
                   '@ misc{x,author={Able Fox},title=v,year=2024}',
                   '@\nmisc{y,author={Bo Gale},title={Y},year=2024}']
        self.put("master.bib", "\n".join(records))
        for index, cited in enumerate(("x", "*")):
            bundle = f"bundle-{index}"
            self.put("full.aux", f"\\citation{{{cited}}}\n\\bibstyle{{plain}}\n\\bibdata{{master}}\n")
            self.put("subset.aux", f"\\citation{{{cited}}}\n\\bibstyle{{plain}}\n\\bibdata{{{bundle}/references}}\n")
            result = subprocess.run([sys.executable, CLI, "full.aux", "-o", bundle],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("full", "subset"):
                res = subprocess.run(["bibtex", name], cwd=self.root, capture_output=True)
                self.assertEqual(res.returncode, 0, res.stdout)
            self.assertEqual((self.root / "full.bbl").read_bytes(), (self.root / "subset.bbl").read_bytes())
            saved = (self.root / bundle / "references.bib").read_text()
            self.assertTrue(all(record in saved for record in records[:3]))
            self.assertEqual(records[3] in saved, cited == "*")

    def test_texlive_examples(self):
        bib = subprocess.check_output(['kpsewhich','xampl.bib'], text=True).strip()
        shutil.copyfile(bib, self.root/'library.bib')
        for subset in ('article-crossref,book-crossref,inbook-full', '*'):
            with self.subTest(subset=subset):
                for name, db in [('full','library'), ('small','bundle/references')]:
                    self.put(name+'.aux', f'\\citation{{{subset}}}\n\\bibstyle{{plain}}\n\\bibdata{{{db}}}\n')
                cmd = [sys.executable, CLI, 'full.aux', '-o', 'bundle']
                p = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stderr)
                for name in ('full','small'):
                    run = subprocess.run(['bibtex', name], cwd=self.root, capture_output=True, text=True)
                    self.assertLess(run.returncode, 2, run.stdout)
                self.assertEqual((self.root/'full.bbl').read_bytes(), (self.root/'small.bbl').read_bytes())
                report = json.loads((self.root/'bundle/sources.json').read_text())
                digest = hashlib.sha256((self.root/'full.bbl').read_bytes()).hexdigest()
                print(f'TeX Live xampl.bib, citations {subset}: {len(report["records"])} retained, identical .bbl {digest}')
                shutil.rmtree(self.root/'bundle')

if __name__ == '__main__':
    unittest.main()
