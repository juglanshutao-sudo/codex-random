"""Exercise the normal CLI on the supplied real-media fixture, with isolated copies."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from urllib.parse import unquote
import opentimelineio as otio
import reel
from media import timecode_frame

HERE = Path(__file__).resolve().parent
FIXTURE = HERE/'examples/night-shift'


class ReconnectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        shutil.copytree(FIXTURE, self.work/'cut')
        self.source = self.work/'cut/edit.otio'
        self.root = self.work/'cut/media'
        self.plan = self.work/'plan.json'

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(HERE/'reel.py'), *map(str,args)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout+result.stderr)
        return result.stdout if ok else result.stderr

    def scan(self):
        self.cli('plan',self.source,self.root,self.plan)
        return json.loads(self.plan.read_text())

    def test_literal_absolute_path_and_encoded_file_url(self):
        self.assertEqual(reel.local_path("/archive/ROLL#3?.mov").name,"ROLL#3?.mov")
        self.assertEqual(reel.local_path("/archive/Slate %20.mov").name,"Slate %20.mov")
        self.assertEqual(reel.local_path("file:///archive/ROLL%233%3F.mov").name,"ROLL#3?.mov")

    def test_full_handoff(self):
        p = self.scan()
        self.assertEqual(['ambiguous','one-compatible','missing'],[g['status'] for g in p['groups']])
        candidates = p['groups'][0]['candidates']
        self.assertEqual(['CARD-A/C0001.mov','CARD-B/C0001.mov'],[f['path'] for f in candidates if not f['reasons']])
        self.assertEqual(1,len(next(f for f in candidates if 'SHORT/' in f['path'])['reasons']))
        self.assertIn('one-compatible',self.cli('show', self.plan))
        output=self.work/'handoff'
        self.cli('apply',self.plan,output,'--choose','G001=CARD-A/C0001.mov','--choose','G002=CARD-A/Slate %20.mov')
        receipt=json.loads((output/'receipt.json').read_text())
        self.assertEqual(receipt['reopened_clips'],5)
        self.assertEqual(receipt['output_sha256'],hashlib.sha256((output/'reconnected.otio').read_bytes()).hexdigest())
        for row in receipt['decisions'][:2]:
            self.assertEqual(row['sha256'],hashlib.sha256((output/unquote(row['target'])).read_bytes()).hexdigest())
        t=otio.adapters.read_from_file(str(output/'reconnected.otio'))
        self.assertEqual(t.find_clips()[0].media_references()['proxy'].target_url,'file:///offline/proxy.mov')
        self.assertEqual(t.find_clips()[3].media_reference.target_url,'file:///offline/CARD-A/missing.mov')
        self.assertIn('exists',self.cli('apply',self.plan,output,ok=False))

    def test_without_choices_never_autolinks(self):
        self.scan()
        out=self.work/'none'
        self.cli('apply',self.plan,out)
        self.assertEqual(json.loads(self.source.read_bytes()),json.loads((out/'reconnected.otio').read_bytes()))

    def test_changed_candidate_and_source(self):
        self.scan()
        p=self.root/'CARD-A/C0001.mov'
        with p.open('ab') as h:
            h.write(b'changed')
        self.assertIn('changed',self.cli('apply',self.plan,self.work/'bad','--choose','G001=CARD-A/C0001.mov',ok=False))
        self.source.write_text(self.source.read_text()+'\n')
        self.assertIn('source changed',self.cli('apply',self.plan,self.work/'bad',ok=False))
        self.assertFalse((self.work/'bad').exists())

    def test_wrong_choice_and_corrupt_video(self):
        (self.root/'CARD-B/C0001.mov').write_bytes(b'not video')
        p=self.scan()
        self.assertEqual(p['groups'][0]['status'],'one-compatible')
        self.assertIn('compatible candidate',self.cli('apply',self.plan,self.work/'bad','--choose','G001=CARD-B/C0001.mov',ok=False))

    def test_directory_creation_order_keeps_ambiguity(self):
        groups = self.scan()['groups']
        reverse = self.work/'reverse'
        for item in sorted(self.root.rglob('*.mov'), reverse=True):
            target = reverse/item.relative_to(self.root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item, target)
        reordered = self.work/'reverse.json'
        self.cli('plan', self.source, reverse, reordered)
        self.assertEqual(groups, json.loads(reordered.read_bytes())['groups'])

    def test_relative_slot_preserves_original_location(self):
        d=json.loads(self.source.read_text())
        c=d['tracks']['children'][0]['children'][0]
        c['media_references']['proxy']['target_url']='media/CARD-B/C0001.mov'
        self.source.write_text(json.dumps(d))
        self.scan()
        out=self.work/'transfer'
        self.cli('apply',self.plan,out)
        t=otio.adapters.read_from_file(str(out/'reconnected.otio'))
        url=t.find_clips()[0].media_references()['proxy'].target_url
        self.assertEqual((out/unquote(url)).resolve(),self.root/'CARD-B/C0001.mov')

    def test_reel_identity_drop_and_source_boundary(self):
        fps=Fraction(30000,1001)
        self.assertEqual(17982,timecode_frame('00:10:00;00',fps))
        self.assertRaises(ValueError,timecode_frame,'00:01:00;00',fps)
        self.assertRaises(ValueError,timecode_frame,'00:01:x',fps)
        use=dict(rate='24',start='0',end='48',origin='0',reel='A',location='s')
        info=dict(fps='24',timecode_frame=None,frames=48,reel='B')
        self.assertIn('reel tag mismatch',str(reel.evaluate(dict(uses=[use]),info)))
        info['reel']='A'
        self.assertEqual([],reel.evaluate(dict(uses=[use]),info))
        use['end']='49'
        self.assertIn('outside',str(reel.evaluate(dict(uses=[use]),info)))


if __name__=='__main__':
    unittest.main(verbosity=2)
