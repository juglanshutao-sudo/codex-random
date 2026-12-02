import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

DESK = Path(__file__).resolve().parents[1] / 'desk.py'


class DeskCLI(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.db = self.folder / 'desk.sqlite'
        self.call('asset','A','--clean','15')
        self.call('asset','B')
        self.call('kit','K','A','B')

    def argv(self, *args, clock='08:00'):
        at = ['--at', self.stamp(clock)] if clock else []
        return [sys.executable, str(DESK), '--db', str(self.db), *at, *args]

    def stamp(self, t):
        return '2030-01-01T' + t + 'Z'

    def call(self, *args, clock='08:00', reject=None):
        proc = subprocess.run(self.argv(*args,clock=clock), capture_output=True,text=True)
        if reject:
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn(reject,proc.stderr)
            return
        self.assertEqual(proc.returncode,0,proc.stderr)
        return json.loads(proc.stdout)

    def reserve(self, key, target, start, end, **opts):
        return self.call('reserve', key, 'lab', target, self.stamp(start), self.stamp(end), **opts)

    def test_concurrent_kit_and_member_one_winner(self):
        jobs = [subprocess.Popen(self.argv('reserve',key,'lab',target,self.stamp('09:00'),self.stamp('10:00')),
                                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                for key,target in [('one','K'),('two','B')]]
        results = [job.communicate(timeout=15) for job in jobs]
        self.assertEqual(sorted(job.returncode for job in jobs),[0,2],results)
        self.assertEqual(len(self.call('report',clock=None)['bookings']),1)
        self.assertEqual(len(self.call('audit',clock=None)),4)

    def test_boundary_and_failed_adjust_preserve_original(self):
        self.reserve('first','A','09:00','10:00')
        self.reserve('second','K','10:15','11:00')
        original = self.call('audit',clock=None)
        self.call('adjust','second',self.stamp('10:14'),self.stamp('11:00'),reject='reserved by first')
        self.assertEqual(original,self.call('audit',clock=None))
        self.call('adjust','second',self.stamp('11:00'),self.stamp('12:00'))
        self.assertEqual(original,self.call('audit',clock=None)[:-1])
        self.assertEqual(self.call('audit',clock=None)[-1]['events'][0]['old'],
                         [self.stamp('10:15'),self.stamp('11:00')])

    def test_overdue_custody_survives_clock_and_actual_clean(self):
        self.reserve('late','A','09:00','09:30')
        self.reserve('next','K','09:45','11:00')
        self.call('checkout','late',clock='09:00')
        self.call('tick',clock='09:45')
        self.call('checkout','next',clock='09:46',reject='waiting')
        self.call('quarantine','A','fault',clock='09:46',reject='return checked-out')
        self.call('return','late','A',clock='10:00')
        self.call('tick',clock='10:14')
        self.assertEqual(self.call('report',clock=None)['bookings']['next']['state'],'waiting')
        self.call('checkout','next',clock='10:15')
        self.call('return','next','A',clock='10:16')
        self.call('return','next','A',clock='10:16',reject='not outstanding')
        self.assertEqual(self.call('report',clock=None)['bookings']['next']['outstanding'],['B'])
        self.call('tick',clock='10:15',reject='backwards')

    def test_restore_rejects_corrupt_and_existing(self):
        self.call('quarantine','A','water')
        self.call('reserve','q','Lee','K',self.stamp('09:00'),self.stamp('10:00'),'--wait')
        self.call('repair','A')
        backup = str(self.folder/'backup.json')
        self.call('export',backup,clock=None)
        self.call('export',backup,clock=None,reject='File exists')
        self.call('import',backup,clock=None,reject='empty counter')
        original = json.loads(Path(backup).read_text())
        original['records'][-1]['events'] = []
        Path(backup).write_text(json.dumps(original))
        self.db = self.folder/'empty.sqlite'
        self.call('import',backup,clock=None,reject='differ from replay')
        self.assertEqual(self.call('audit',clock=None),[])
