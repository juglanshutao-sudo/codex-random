import copy,json,math,tempfile,unittest
from pathlib import Path
from pinjoint.audit import audit
from pinjoint.score import load,ScoreError
from pinjoint.engine import sample
from pinjoint.export import export_score
from pinjoint.templates import make_template

class ReviewFixes(unittest.TestCase):
    def test_nonfinite_and_wrong_numeric_types(self):
        s=make_template(); f=sample(s,end=.05)[:1]
        def leaves(obj,path=()):
            if isinstance(obj,dict):
                for k,v in obj.items():yield from leaves(v,path+(k,))
            elif isinstance(obj,list):
                for k,v in enumerate(obj):yield from leaves(v,path+(k,))
            elif isinstance(obj,(int,float)) and not isinstance(obj,bool):yield path
        paths=list(leaves(f[0]))
        for path in paths:
            for bad in (float('nan'),float('inf'),-float('inf'),True,'0',None):
                with self.subTest(path=path,bad=repr(bad)):
                    frames=copy.deepcopy(f);obj=frames[0]
                    for key in path[:-1]:obj=obj[key]
                    obj[path[-1]]=bad
                    self.assertFalse(audit(s,frames)['passed'])
        for bad in (None,{},'poses',[None]):
            with self.subTest(structure=bad):self.assertFalse(audit(s,bad)['passed'])

    def test_force_preserves_foreign_and_marker_directories(self):
        s=make_template()
        for manifest in ({'name':'Other application'},{'format':'pinjoint-export/v1'}):
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'foreign';p.mkdir();(p/'manifest.json').write_text(json.dumps(manifest));(p/'precious.txt').write_bytes(b'preserve me')
                before={x.name:x.read_bytes() for x in p.iterdir()}
                with self.assertRaises(ScoreError):export_score(s,p,fps=1,formats=['sheet'],overwrite=True)
                self.assertEqual(before,{x.name:x.read_bytes() for x in p.iterdir()})

    def test_valid_export_and_mixed_directory(self):
        s=make_template();s['stage'].update(width=320,height=240)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'take';export_score(s,p,end=1,fps=2,formats=['sheet'])
            export_score(s,p,end=1,fps=2,formats=['sheet'],overwrite=True)
            (p/'precious.txt').write_text('external note')
            with self.assertRaises(ScoreError):export_score(s,p,end=1,fps=2,formats=['sheet'],overwrite=True)
            self.assertEqual((p/'precious.txt').read_text(),'external note')
            (p/'precious.txt').unlink();(p/'audit.json').write_text('{}')
            with self.assertRaises(ScoreError):export_score(s,p,end=1,fps=2,formats=['sheet'],overwrite=True)

if __name__=='__main__':unittest.main(verbosity=2)
