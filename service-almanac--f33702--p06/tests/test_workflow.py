import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CAIRNS = ROOT / 'examples/cairns-20261201.zip'


def run(*args):
    return subprocess.run([sys.executable, '-B', ROOT / 'almanac.py', *map(str, args)],
                          capture_output=True, text=True)


def fixture(path, **changes):
    tables = {
        'agency': 'agency_name,agency_timezone\nTest,Australia/Brisbane\n',
        'routes': 'route_id,route_short_name,route_long_name\nR,007,Loop\n',
        'calendar_dates': 'service_id,date,exception_type\nx,20260102,1\ny,20260103,1\n',
        'trips': 'route_id,service_id,trip_id\nR,x,t1\nR,x,t2\nR,y,t3\nR,y,t4\n',
        'stop_times': ('trip_id,stop_sequence,departure_time\nt1,10,24:02:00\nt1,2,23:58:00\n'
                       't2,1,48:10:00\nt3,1,0:00:00\nt4,1,0:00:00\n'),
        'frequencies': ('trip_id,start_time,end_time,headway_secs,exact_times\n'
                        't3,23:59:00,24:11:00,300,1\nt4,23:59:00,24:11:00,300,0\n')
    }
    tables.update(changes)
    with zipfile.ZipFile(path, 'w') as z:
        for name, body in tables.items():
            z.writestr(name + '.txt', body)


class PublicWorkflow(unittest.TestCase):
    def test_agency_christmas_and_route_exports(self):
        report = run(CAIRNS, '2026-12-04', '2026-12-25','--format','json')
        self.assertEqual(report.returncode,0,report.stderr)
        data=json.loads(report.stdout)
        a,b=data['days']
        self.assertEqual([a['network'][k]['scheduled'] for k in ('service','civil','late','carry_in','carry_out')],[721,719,2,0,2])
        self.assertEqual([b['network'][k]['scheduled'] for k in ('service','civil','late')],[429,429,0])
        self.assertEqual((a['service_routes'], b['service_routes']), (23,16))
        self.assertEqual(data['change']['service'],[-292,-292])
        self.assertIn('removed',b['calendar'].values())
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'routes.csv'
            written=run(CAIRNS,'2026-12-04','2026-12-25','--format','csv','--output',out)
            self.assertEqual(written.returncode,0,written.stderr)
            with out.open() as f: rows=list(csv.DictReader(f))
            self.assertEqual(sum(int(r['service_delta_low']) for r in rows),-292)

    def test_exception_only_late_and_frequency_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            feed=Path(temp)/'edge.zip'
            fixture(feed)
            cmd=(feed,'2026-01-03','2026-01-04')
            res=run(*cmd,'--format','json')
            self.assertEqual(res.returncode,0,res.stderr)
            a,b=json.loads(res.stdout)['days']
            self.assertEqual(a['network']['service'],dict(scheduled=3,headway_min=2,headway_max=3))
            self.assertEqual(a['network']['late'],dict(scheduled=2,headway_min=2,headway_max=3))
            self.assertEqual(b['network']['civil'],dict(scheduled=3,headway_min=2,headway_max=3))
            ledger=run(*cmd,'--format','ledger')
            rows=list(csv.DictReader(io.StringIO(ledger.stdout)))
            transfer=next(r for r in rows if r['trip_id']=='t2')
            self.assertEqual((transfer['service_day'],transfer['report_day'],transfer['start']),('2026-01-02','2026-01-04','48:10:00'))

    def test_invalid_feed_preserves_existing_export(self):
        with tempfile.TemporaryDirectory() as temp:
            feed=Path(temp)/'bad.zip'
            fixture(feed,calendar_dates='service_id,date,exception_type\nx,20260102,1\nx,20260102,2\n')
            out=Path(temp)/'saved.csv'
            out.write_text('previous')
            result=run(feed,'2026-01-02','2026-01-03','--output',out)
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertIn('calendar_dates.txt',result.stderr)
            self.assertEqual(out.read_text(),'previous')
