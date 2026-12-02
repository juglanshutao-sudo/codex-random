import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

DESK = Path(__file__).resolve().parents[1] / 'desk.py'


def t(hhmm):
    return '2032-04-05T' + hhmm + 'Z'


class PlanTransactions(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.db = self.folder/'counter.sqlite'
        self.call('asset','A','--clean','5',at='08:00')
        self.call('asset','B',at='08:00')
        self.call('kit','K','A','B',at='08:00')
        self.req = ['K','20',t('09:00'),t('10:00')]

    def argv(self,*args,at=None):
        flags = ['--at',t(at)] if at else []
        return [sys.executable,str(DESK),'--db',str(self.db),*flags,*args]

    def call(self,*args,at=None,error=None):
        p = subprocess.run(self.argv(*args,at=at),capture_output=True,text=True)
        if error:
            self.assertEqual(p.returncode,2,p.stderr)
            self.assertIn(error,p.stderr)
        else:
            self.assertEqual(p.returncode,0,p.stderr)
            return json.loads(p.stdout)

    def race(self, commands, error):
        procs = [subprocess.Popen(self.argv(*args,at='08:00'), stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE,text=True) for args in commands]
        results = [p.communicate(timeout=15) for p in procs]
        self.assertEqual(sorted(p.returncode for p in procs),[0,2],results)
        self.assertIn(error,''.join(err for _,err in results))

    def test_revisions_and_competing_application(self):
        self.race([['plan','job',*self.req]]*2,'revision conflict')
        self.race([['plan','job','A','10',t('09:10'),t('10:00'),'--revision','1'],
                   ['plan','job','B','11',t('09:20'),t('11:00'),'--revision','1']], 'revision conflict')
        current = self.call('show-plan','job')
        self.assertEqual(current['revision'],2)
        self.assertIn(current['result']['target'],['A','B'])
        self.call('book-plan','job','1','bad','X',at='08:00',error='stale plan revision')
        self.race([['book-plan','job','2',k,'Mina'] for k in ['one','two']], 'reserved by')
        self.assertEqual(len(self.call('report')['bookings']),1)
        path = str(self.folder/'b.json')
        self.call('export',path)
        self.db = self.folder/'other.db'
        self.call('import',path)
        self.assertEqual(self.call('show-plan','job'),current)
        self.assertEqual(len(self.call('audit')),6)

    def test_custody_forecast_partial_return_and_clock_failure(self):
        self.call('reserve','loan','Lee','K',t('08:00'),t('08:10'),at='08:00')
        self.call('checkout','loan',at='08:00')
        self.call('return','loan','A',at='08:05')
        win = self.call('find-slot','K','5',t('08:05'),t('08:15'))
        self.assertEqual(win['earliest'],dict(start=t('08:10'),end=t('08:15')))
        self.assertEqual([a['serial'] for a in win['assumptions']],['B'])
        self.call('plan','p','K','5',t('08:05'),t('08:15'),at='08:05')
        history = self.call('audit')
        self.call('book-plan','p','1','bad','X',at='08:10',error='overdue with loan')
        self.assertEqual(history,self.call('audit'))
        self.call('tick',at='08:10')
        overdue = self.call('find-slot','K','5',t('08:10'),t('08:15'))
        self.assertEqual(overdue['unknown'],[dict(serial='B',kind='overdue',booking='loan',due=t('08:10'))])
        self.assertIsNone(overdue['earliest'])
        self.call('return','loan','B',at='08:11')
        self.call('book-plan','p','1','bad','X',at='08:11',error='counter time')
        self.assertEqual(self.call('show-plan','p')['result']['earliest'],win['earliest'])

    def test_waiting_not_committed_and_known_no_slot(self):
        self.call('quarantine','A','broken',at='08:00')
        self.call('reserve','wait','Mina','K',t('08:10'),t('09:00'),'--wait',at='08:00')
        free = self.call('find-slot','B','50',t('08:10'),t('09:00'))
        self.assertEqual(free['earliest']['start'],t('08:10'))
        self.call('repair','A',at='08:00')
        busy = self.call('find-slot','B','50',t('08:10'),t('09:00'))
        self.assertEqual(busy['status'],'no-slot')
        self.assertEqual(busy['blockers'][0]['booking'],'wait')
        self.assertEqual(self.call('find-slot','B','51',t('08:10'),t('09:00'))['status'],'too-short')
        self.call('find-slot','B','0',t('08:10'),t('09:00'),error='positive')
        self.call('find-slot','MISSING','1',t('08:10'),t('09:00'),error='unknown asset')
