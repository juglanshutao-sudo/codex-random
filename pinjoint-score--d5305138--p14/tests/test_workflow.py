import copy
import json
import tempfile
import unittest
import hashlib
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pinjoint.templates import make_template
from pinjoint.score import save,load,ScoreError,set_key
from pinjoint.engine import sample
from pinjoint.export import export_score,reopen_export
from pinjoint.audit import audit
from pinjoint.cli import main

class WorkflowSemantics(unittest.TestCase):
    def test_saved_edit_and_reopen(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'score.json'; changed=Path(td)/'changed.json'
            save(make_template(),source)
            original=source.read_bytes()
            with redirect_stdout(StringIO()):
                code=main(['key',str(source),'--track','right_arm','--time','2.5','--value','1.0','2.8','--curve','smoother','--out',str(changed)])
            self.assertEqual(code,0)
            self.assertEqual(original,source.read_bytes())
            reopened=load(changed)
            self.assertIn({'time':2.5,'value':[1.,2.8],'curve':'smoother'},reopened['tracks']['targets']['right_arm'])
            with redirect_stderr(StringIO()):
                code=main(['key',str(source),'--track','root','--time','-1','--value','0','1','--out',str(changed),'--force'])
            self.assertEqual(code,2)
            self.assertEqual(load(changed),reopened)

    def test_export_replay_range_and_hash(self):
        with tempfile.TemporaryDirectory() as td:
            s=make_template();s['stage'].update(width=320,height=240)
            out=Path(td)/'a'; again=Path(td)/'b'
            m=export_score(s,out,start=1,end=2,fps=4,formats=['svg','png','sheet'])
            self.assertEqual(m['frame_count'],4)
            self.assertEqual(m['first_score_time'],1)
            self.assertEqual(m['last_score_time'],1.75)
            score,settings=reopen_export(out)
            export_score(score,again,**settings)
            self.assertEqual((out/'poses.json').read_bytes(),(again/'poses.json').read_bytes())
            self.assertEqual((out/'representative.svg').read_bytes(),(again/'representative.svg').read_bytes())
            self.assertEqual(m['source_sha256'],hashlib.sha256((out/'recipe.json').read_bytes()).hexdigest())
            with self.assertRaises(ScoreError):export_score(s,Path(td),overwrite=True,formats=['sheet'])

    def test_audit_catches_tampered_contacts_and_lengths(self):
        s=make_template();f=sample(s,end=.1)
        self.assertTrue(audit(s,f)['passed'])
        bad=copy.deepcopy(f);bad[0]['chains']['left_leg']['locked']=False
        bad[0]['chains']['left_leg']['target']=[3,3]
        self.assertFalse(audit(s,bad)['passed'])
        bad=copy.deepcopy(f);bad[0]['chains']['left_arm']['points'][1][0]+=.2
        self.assertFalse(audit(s,bad)['checks']['fixed_bone_lengths'])
        self.assertFalse(audit(s,[])['passed'])

    def test_exact_end_contact_and_release_boundary(self):
        from pinjoint.score import active_contacts
        s=make_template('step')
        self.assertIn('left_leg',active_contacts(s,.79))
        self.assertNotIn('left_leg',active_contacts(s,.8))
        self.assertIn('left_leg',active_contacts(s,2.1))
        self.assertIn('right_leg',active_contacts(s,6))

if __name__=='__main__':unittest.main(verbosity=2)
