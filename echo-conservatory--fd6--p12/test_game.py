import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from ecology import Intent, Room, resolve, solve, tick
from game import View
from journal import BASE, Journal, ROOMS


class EcologyTests(unittest.TestCase):
    def test_crossing_and_vacating(self):
        intent = lambda a,b: Intent((0,a),(0,b),'')
        for other, end, label in [(0,((0,0),(0,1)),'crossing'),(2,((0,1),(0,2)),'')]:
            intents = dict(newt=intent(1,other),moth=intent(0,1))
            self.assertEqual(resolve(intents),(end,label))

    def test_orientation_when_unique(self):
        data = dict(id='test',name='test',note='',bloom='',map=['1......'],
                    start=[(0,2),(0,4)],goals=[(0,1),(0,5)],range=[5],strikes=1,beats=1)
        for reflect in (False,True):
            if reflect:
                data.update(map=['......1'],start=[(0,4),(0,2)],goals=[(0,5),(0,1)])
            r = Room(data)
            self.assertEqual(tick(r,r.initial,'1').state[:2],r.goals)

    def test_campaign_public_replay(self):
        out = subprocess.check_output([sys.executable,BASE/'game.py','--replay',BASE/'evidence/restoration.json'],text=True)
        self.assertEqual(out,(BASE/'evidence/restoration.txt').read_text())
        self.assertIn('Last Canopy / restored / 7 rooms',out)

    def test_loader_rejects_impossible_journals(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'tape'
            for tapes in [[[],[]],[['9']],[['1','1']],[[{}]],[['wait']*4]]:
                data=Journal().record()
                data['tapes']=tapes
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    Journal.load(path)

    def test_loss_undo_preview_restart_save_and_resume(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'my tape.json'
            commands = '\n'.join(['look 1','???','wait','wait','wait','undo','restart','1','next','1',f'save "{path}"','quit',''])
            first=subprocess.check_output([sys.executable,BASE/'game.py','--plain'],text=True,input=commands)
            self.assertIn('ROOM FELL QUIET',first)
            self.assertIn('FORECAST',first)
            self.assertIn('No beat spent',first)
            second=subprocess.check_output([sys.executable,BASE/'game.py','--load',path],text=True,input='undo\n1\nwait\n2\nnext\nquit\n')
            self.assertIn('Took back 1', second)
            self.assertIn('Compass Fern',second)
            self.assertEqual(Journal.load(path).tapes,[['1'],['1']])

    def test_solver_and_render_width(self):
        for i,room in enumerate(ROOMS):
            j=Journal(i)
            for action in solve(room,j.state):
                j.apply(action)
            self.assertEqual(room.status(j.state),'restored')
            self.assertLessEqual(max(map(len,View(32,False).screen(j).splitlines())),32)
            status=j.state
            j.undo()
            self.assertEqual(j.state.beats,status.beats+1)


if __name__=='__main__':
    unittest.main()
