import io
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

from audit import audit, read_package
from gift import BankError, read_bank
from package import write_bank

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'examples/field-notes.gift'


class PressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.zip = Path(self.tmp.name) / 'deliver.zip'
        self.bank = read_bank(SOURCE.read_text())
        write_bank(self.zip, self.bank)

    def test_source_oracle_all_scores(self):
        # Fixed oracle from the printed sample, independent of parser weights and
        # compiler code. Bit k selects source choice k, starting at bit zero.
        items = [v for _, v in read_package(self.zip)]
        single = [(), ('C1',), ('C2',), ('C3',), ('C4',)]
        self.assertEqual([items[0].evaluate(s)[0] for s in single], [0,0,1,.5,-.25])
        by_mask = [0,.5,.5,1,0,0,0,0,0,.25,.25,.75,0,0,0,0]
        for mask, score in enumerate(by_mask):
            selection = tuple('C'+str(i+1) for i in range(4) if mask & (1<<i))
            self.assertEqual(items[1].evaluate(selection)[0], Decimal(str(score)))
        for item, expected in zip(items[2:], ([0,1,0],[0,0,1])):
            self.assertEqual([item.evaluate(s)[0] for s in [(), ('C1',), ('C2',)]], expected)
        self.assertEqual(audit(self.bank, self.zip, io.StringIO()), 27)

    def test_feedback_visibility(self):
        items = [v for _, v in read_package(self.zip)]
        self.assertEqual(items[0].evaluate(())[1], [])
        self.assertEqual(items[0].evaluate(('C3',))[1], ['The digits survive, but the separator is missing.',
                                                        'Compare the transcription with the physical label.'])
        self.assertEqual(items[3].evaluate(('C1',))[1], ['The two signs differ.', 'Save the image alongside the text.'])
        self.assertEqual(items[2].evaluate(('C1',))[1], ['Yes, reproduce visible marks.'])

    def test_syntax_locations(self):
        for body, reason in [
            ('{}', 'essay'), ('{#2}', 'numerical'), ('{=A=B}', 'short-answer'),
            ('{=A -> B}', 'matching'), ('{=A~B} suffix', 'missing-word'),
            ('{~%45%A ~%50%B}', 'total'), ('{=A ~%101%B}', 'percentage'),
            ('{=A ~%x%B}', 'weight'), ('{=A ~[markdown]**B**}', 'format'),
            ('{=A ~[html]<b>B</b>}', 'markup'), ('{T', 'balanced'),
            ('{T#oops#yes#more}', 'extra'), ('{=A ~}', 'empty option')]:
            with self.subTest(body=body), self.assertRaisesRegex(BankError, f'line 2, column [0-9]+: .*{reason}'):
                read_bank('\nQuestion '+body)
        with self.assertRaisesRegex(BankError,'category'):
            read_bank('$CATEGORY: Unit 1')

    def test_escapes_multiline_xml_and_duplicate_titles(self):
        raw = r'::A\:\:B::[plain]Compare \{x\}\n<&> {=\= ~\~ ~\#}'.replace('\n','\r\n')
        bank = read_bank('\ufeff'+raw+'\r\n\r\n::A\\:\\:B::P? {F}')
        write_bank(self.zip,bank)
        items = [v for _,v in read_package(self.zip)]
        self.assertEqual(items[0].prompt, 'Compare {x}\n<&>')
        self.assertEqual(list(items[0].labels.values()), ['=', '~', '#'])
        self.assertEqual(items[0].title, 'A::B')
        self.assertEqual(items[0].title, items[1].title)
        self.assertNotEqual(items[0].key, items[1].key)
        self.assertEqual(audit(bank,self.zip,io.StringIO()),7)

    def test_plain_html_character_data(self):
        bank = read_bank('[html]A   &amp;\n B? {=yes ~no}')
        self.assertEqual(bank[0].prompt, 'A & B?')
        with self.assertRaisesRegex(BankError, r'line 1, column 12: unsupported escape'):
            read_bank(r'[plain]    \x? {T}')

    def test_comment_inside_multiline_question(self):
        bank = read_bank('Choose {\n=One\n // comment =bad\n~Two\n}')
        self.assertEqual(len(bank[0].choices),2)

    def test_atomic_failure_and_repair(self):
        expected = self.zip.read_bytes()
        for name, status in [('repair',2), ('repaired',0)]:
            out = subprocess.run([sys.executable,'press.py','convert',f'examples/{name}.gift','-o',self.zip],
                                 cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(out.returncode,status)
            if status:
                self.assertIn('line 3, column',out.stderr)
                self.assertEqual(self.zip.read_bytes(),expected)
        self.assertEqual(len(read_package(self.zip)),2)
        self.assertEqual(list(self.zip.parent.glob('.press-*')),[])

    def test_tampered_score_does_not_publish_review(self):
        with zipfile.ZipFile(self.zip) as f:
            files = {p:f.read(p) for p in f.namelist()}
        item = 'items/ITEM_0001.xml'
        files[item] = files[item].replace(b'identifier="SCORE"><qti-map-response',
                                          b'identifier="SELECTED"><qti-map-response')
        with zipfile.ZipFile(self.zip,'w') as f:
            for name,data in files.items():
                f.writestr(name,data)
        report = self.zip.with_suffix('.csv')
        report.write_text('existing review')
        r = subprocess.run([sys.executable,'press.py','review',SOURCE,self.zip,'-o',report],cwd=ROOT,capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(report.read_text(),'existing review')

    def test_demo_reproducible(self):
        self.assertEqual(self.zip.read_bytes(),(ROOT/'examples/field-notes.zip').read_bytes())
        report = io.StringIO()
        audit(self.bank,self.zip,report)
        self.assertEqual(report.getvalue(),(ROOT/'examples/review.csv').read_text())


if __name__ == '__main__':
    unittest.main()
