import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from folder_vote import Model, approved, evaluate, features, make_plan, read, relative, rows

ROOT=Path(__file__).parent
DATA=read(ROOT/'examples/labelled.json')


class ClassifierTests(unittest.TestCase):
    def test_unknown_and_masking(self):
        model=Model(DATA)
        self.assertIsNone(model.predict("Accounts/noise-490.pdf")["suggestion"])
        self.assertNotIn("dir=accounts",features("Accounts/invoice.png",model.masked))
        known=model.predict("inbox/invoice-77.pdf")
        self.assertEqual(known["suggestion"],"Accounts")
        self.assertAlmostEqual(sum(x[1] for x in known["evidence"]),known["margin"],places=4)

    def test_corrections(self):
        reviewed=read(ROOT/'examples/reviewed.json')
        self.assertEqual(approved(DATA,reviewed)[1]['label'],'Design')
        bad=copy.deepcopy(reviewed)
        bad['items'][0]['similarity']=345
        with self.assertRaises(ValueError):approved(DATA,bad)
        bad=copy.deepcopy(reviewed)
        bad['items'][0]['decision']=None
        with self.assertRaises(ValueError):approved(DATA,bad)
        with self.assertRaises(ValueError):approved(DATA[::-1],reviewed)
        reviewed['items'][0]['decision']={'skip':True}
        self.assertEqual(len(approved(DATA,reviewed)),3)

    def test_groups_and_duplicates(self):
        out=evaluate(DATA)
        self.assertEqual(len(out['rows']),len({r['path'] for r in DATA}))
        for record in out['rows']:
            excluded=[r for r in DATA if r['group']!=record['group']]
            self.assertEqual(record['suggestion'],Model(excluded).predict(record['path'])['suggestion'])
        with self.assertRaises(ValueError):rows([DATA[0],DATA[0]])
        for s in ['/a','../b','a//b','C:/foo','a\\b','']:
            with self.subTest(s=s),self.assertRaises(ValueError):relative(s)

    def test_rejected_write_retains_output(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'keep.json'
            out.write_text('keep')
            cmd=[sys.executable,str(ROOT/'folder_vote.py'),'export',str(ROOT/'examples/labelled.json'),
                 str(ROOT/'evidence/proposed.json'),str(out)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(out.read_text(),'keep')
