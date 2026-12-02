import copy,hashlib,json,math,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from pinjoint.audit import audit
from pinjoint.score import load,ScoreError
from pinjoint.engine import sample
from pinjoint.export import export_score
from pinjoint.templates import make_template

def inventory(path):
    return {p.relative_to(path).as_posix():('link',str(p.readlink())) if p.is_symlink() else ('file',p.read_bytes()) if p.is_file() else ('directory',) for p in path.rglob('*')}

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

    def test_unsafe_paths_symlinks_extra_directories_and_metadata(self):
        s=make_template();s['stage'].update(width=320,height=240)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'source';export_score(s,source,end=1,fps=2,formats=['sheet'])
            outside=root/'precious.txt';outside.write_bytes(b'outside this export')
            for kind in ('traversal','extra_directory','file_symlink','destination_symlink','frame_count_type','audit_summary'):
                with self.subTest(kind=kind):
                    p=root/kind
                    if kind=='destination_symlink':p.symlink_to(source,target_is_directory=True)
                    else:shutil.copytree(source,p)
                    m=json.loads((p/'manifest.json').read_text())
                    if kind=='traversal':
                        m['files']['../precious.txt']={'bytes':outside.stat().st_size,'sha256':hashlib.sha256(outside.read_bytes()).hexdigest()}
                    elif kind=='extra_directory':(p/'external-notes').mkdir()
                    elif kind=='file_symlink':
                        (p/'audit.json').unlink();(p/'audit.json').symlink_to(source/'audit.json')
                    elif kind=='frame_count_type':m['frame_count']=float(m['frame_count'])
                    elif kind=='audit_summary':m['audit_passed']=not m['audit_passed']
                    if kind in ('traversal','frame_count_type','audit_summary'):(p/'manifest.json').write_text(json.dumps(m))
                    before=inventory(p)
                    with self.assertRaises(ScoreError):export_score(s,p,end=1,fps=2,formats=['sheet'],overwrite=True)
                    self.assertEqual(before,inventory(p));self.assertEqual(outside.read_bytes(),b'outside this export')

    def test_late_foreign_addition_is_preserved(self):
        from pinjoint.render import contact_sheet
        s=make_template();s['stage'].update(width=320,height=240)
        for exists in (True,False):
            with self.subTest(existing_export=exists),tempfile.TemporaryDirectory() as td:
                p=Path(td)/'take'
                if exists:export_score(s,p,end=1,fps=2,formats=['sheet'])
                original=inventory(p) if exists else {}
                def add_external_file(*args,**kwargs):
                    p.mkdir(exist_ok=True);(p/'precious.txt').write_bytes(b'created while rendering')
                    return contact_sheet(*args,**kwargs)
                with patch('pinjoint.export.contact_sheet',side_effect=add_external_file):
                    with self.assertRaises(ScoreError):export_score(s,p,end=1,fps=2,formats=['sheet'],overwrite=True)
                after=inventory(p);self.assertEqual(after.pop('precious.txt'),('file',b'created while rendering'))
                self.assertEqual(original,after)

if __name__=='__main__':unittest.main(verbosity=2)
