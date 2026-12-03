import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cif_input import AXES, number, parse
from volume import geometry, review

CUBE = (ROOT/"examples/cube.cif").read_text()
REAL = (ROOT/"examples/compound_2.cif").read_text()
FIXED = {"source": "test fixture", "fixed": list(AXES[3:])}


def result(text=CUBE, model=None):
    name, block = next(iter(parse(text).items()))
    return review(name, block, model)


def cli(*args):
    return subprocess.run([sys.executable, "-B", ROOT/"desk.py", *args], capture_output=True, text=True)


class TestDesk(unittest.TestCase):
    def test_numeric(self):
        for raw, expected in {"34.5(12)": (34.5,1.2), "3.45E1(12)": (34.5,1.2),
                              "+.100e-2(4)": (.001,.00004), "-1.(0)": (-1,0),
                              "9": (9,None), "?": (None,None), ".": (None,None)}.items():
            self.assertEqual(number(raw), expected)
        for raw in ("'4.1'", "4(2)E2", "4e30000", "12 nm", "nan", ""):
            with self.assertRaises(ValueError):
                number(raw)

    def test_token_boundaries(self):
        pre = """data_M
_ignored '_cell_length_a'
_note
;text
_cell_length_a 500
;
loop_
_foo
_bar
'data_fake' '_x'
12 25
"""
        block = parse(pre + '_CELL_LENGTH_A\n  7.0(2) # keep\n')["M"]
        self.assertEqual((block['a'].text, block['a'].line, block['a'].column), ('7.0(2)', 13, 3))

    def test_malformed_cif(self):
        for extra in ('_CELL_LENGTH_A 7', "data_CuBe", '_x', '_x\n;bad', '''_x "bad''',
                      'loop_\n_x\n_y\n1', '_cell_length_a_pm 1000', '_cell_length_a_su .1',
                      'save_fragment', 'loop_\n_cell_angle_beta\n90'):
            with self.assertRaises(ValueError):
                parse(CUBE+'\n'+extra)
        with self.assertRaises(ValueError):
            parse('#\\#CIF_2.0\n'+CUBE)

    def test_unknown(self):
        r = result()
        self.assertEqual(r['volume_A3'], 1000)
        self.assertIsNone(r['su_A3'])
        self.assertEqual(r['CELLV02']['level'], 'unknown')
        for raw, state in [('?', 'unknown'), ('.', 'inapplicable')]:
            row = result(CUBE.replace('10.00(2)', raw, 1))
            self.assertEqual(row['fields']['a']['state'], state)
            self.assertEqual(row['status'], 'incomplete')
        r = result(CUBE.replace('_cell_volume         1000(6)', ''))
        self.assertEqual(r['fields']['volume']['state'], 'absent')
        self.assertEqual(r['CELLV01']['level'], 'unknown')

    def test_explicit_constraints(self):
        i = result(model=FIXED)
        s = result(model=dict(FIXED, equal=[['a','b','c']]))
        self.assertAlmostEqual(i['su_A3'], math.sqrt(12))
        self.assertEqual(s['su_A3'], 6)
        self.assertEqual(s['variance_terms'][0]['variance_A6'], 36)
        self.assertEqual(s['CELLV02'], i['CELLV02'])

    def test_covariance(self):
        r = result(model=dict(FIXED, correlations=[['a','b',-.5]]))
        self.assertAlmostEqual(r['su_A3'], math.sqrt(8))
        self.assertEqual(r['covariance_terms'][0]['covariance_term_A6'], -4)
        singular = result(model=dict(FIXED, correlations=[['a','b',1],['b','c',1],['a','c',1]]))
        self.assertEqual(singular['su_A3'], 6)

    def test_bad_constraints(self):
        for model in [dict(FIXED, fixed=['a']), dict(FIXED, equal=[['a','alpha']]),
                      dict(FIXED, equal=[['a','b'],['b','c']]),
                      dict(FIXED, correlations=[['a','b',1],['b','c',1],['a','c',-1]]),
                      dict(FIXED, correlations=[['a','alpha',-.1]]),
                      dict(FIXED, correlations=[['b','c',0],['c','b',0]])]:
            self.assertEqual(result(model=model)['status'], 'invalid')
        self.assertEqual(result(CUBE.replace('10.00(2)','10.01(2)',1),
                                dict(FIXED, equal=[['a','b']]))['status'], 'invalid')

    def test_invalid_geometry(self):
        for cell in [[1,1,1,90,60,30], [1,1,1,119,120,122], [1,0,1,90,90,90],
                     [1,1,1,0,90,90]]:
            with self.assertRaises(ValueError):
                geometry(cell)

    def test_alert_boundaries(self):
        no_su = CUBE.replace("10.00(2)","10.00(0)")
        for su, level in [(2,"pass"),(3,"C"),(4,"C"),(5,"B"),(8,"B"),(9,"A")]:
            r = result(no_su.replace("1000(6)",f"1000({su})"), FIXED)
            self.assertEqual(r["CELLV02"]["level"], level)
        for vol, level in [(998,"A"),(999,"pass"),(1000,"pass"),(1001,"pass"),(1002,"A")]:
            r = result(CUBE.replace("1000(6)",str(vol)), FIXED)
            self.assertEqual(r["CELLV01"]["level"], level)

    def test_published(self):
        r = result(REAL)
        self.assertAlmostEqual(r['volume_A3'],1267.74, places=2)
        self.assertAlmostEqual(r['su_A3'],.10, places=2)
        self.assertEqual(r['CELLV01']['level'], 'pass')
        self.assertEqual(r['CELLV02']['level'], 'pass')

    def test_centered_derivatives(self):
        oracle = json.loads((ROOT/'evidence/v0-probe.json').read_text())
        vol, d = geometry(oracle['triclinic'])
        self.assertAlmostEqual(vol, oracle['gemmi_volume'], places=10)
        for k, central in zip(AXES, oracle['central_derivatives']):
            self.assertAlmostEqual(d[k],central,places=7)

    def test_publication_blocks_and_incomplete_structures(self):
        journal = ('data_article\n_journal_year 2024\nloop_\n'
                   '_publ_author_name\n"Test Author"\n')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'deposition.cif'
            path.write_text(journal+CUBE)
            mixed = cli('review',path,'--json')
            self.assertEqual(mixed.returncode,0)
            rows = json.loads(mixed.stdout)['blocks']
            self.assertEqual([r['status'] for r in rows],['publication_metadata','calculated'])
            self.assertEqual(rows[0]['tags'],['_journal_year','_publ_author_name'])
            path.write_text(journal)
            self.assertEqual(cli('review',path,'--json').returncode,1)
            for partial in ['data_other\n_private_value 1\n',
                            'data_other\n_journal_year 2024\n_cell_length_a 7\n',
                            'data_other\n_journal_year 2024\n_atom_site_label C1\n']:
                path.write_text(CUBE+journal+partial)
                mixed = cli('review',path,'--json')
                self.assertEqual(mixed.returncode,1)
                self.assertEqual(json.loads(mixed.stdout)['blocks'][-1]['status'],'incomplete')

    def test_cli_and_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'review.cif'
            raw = (REAL + CUBE).replace('10.1659(4)',"'bad'").replace('\n','\r\n').encode()
            path.write_bytes(raw)
            self.assertEqual(cli('list',path).stdout, 'compound_2\ncube\n')
            multi = cli('review',path,'--json')
            self.assertEqual(multi.returncode,1)
            self.assertEqual([b['status'] for b in json.loads(multi.stdout)['blocks']],['invalid','calculated'])
            out = Path(temp)/"change"
            bad = cli('correct',path,'--block','compound_2','--set','a=-5','--out',out)
            self.assertEqual(bad.returncode,2)
            self.assertFalse(out.exists())
            args = ['correct',path,'--block','Compound_2','--set','a=10.1659(4)','--out',out]
            self.assertEqual(cli(*args).returncode,0)
            self.assertEqual(path.read_bytes(),raw)
            self.assertEqual((out/'corrected.cif').read_bytes(),raw.replace(b"'bad'",b'10.1659(4)'))
            self.assertEqual(cli(*args).returncode,2)
            reopen = cli('review',out/'corrected.cif','--block','compound_2','--json')
            self.assertEqual(json.loads(reopen.stdout),json.loads((out/'after.json').read_text()))
            self.assertEqual(cli('review',path,'--block','banana').returncode,2)


if __name__ == "__main__":
    unittest.main()
