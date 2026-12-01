import csv
import hashlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from xml.etree import ElementTree as ET

import epochweave as ew
from fixtures.make_demo import packet

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT/'fixtures'


def epoch(i, a=None, b=None, rate=F(10), response=True):
    return ew.Epoch(str(i), a, b, rate, response, {})


class Arithmetic(unittest.TestCase):
    def test_exact_timestamp(self):
        a = ew.instant('1970-01-01T00:00:00.123456789012Z')
        self.assertEqual(a, F('0.123456789012'))
        self.assertEqual(a, ew.instant('1970-01-01T01:30:00.123456789012+01:30'))
        self.assertEqual(ew.instant('1969-12-31T23:59:59.25'), F('-0.75'))
        with self.assertRaises(ValueError):
            ew.instant('2024-01-01T00:00:60Z')

    def test_differential_grid_against_direct_membership(self):
        rng = random.Random(180420)
        for run in range(240):
            rate = rng.choice((F(20,3),F(19,7),F(4),F(11,10)))
            t0 = F(rng.randrange(-10,11),7)
            count = rng.randrange(1,90)
            epochs = []
            for i in range(rng.randrange(9)):
                lo = F(rng.randrange(-40,70),8)
                hi = lo+F(rng.randrange(70),8)
                epochs.append(epoch(i,lo if rng.random()<.8 else None,hi if rng.random()<.8 else None))
            idx = 0
            for part in ew.slices(t0,rate,count,epochs,F(1)):
                self.assertEqual(part['start_index'],idx)
                for j in range(idx,part['stop_index']):
                    time = t0+j/rate
                    want = sorted(e.id for e in epochs if (e.start is None or time>=e.start) and (e.end is None or time<=e.end))
                    self.assertEqual(part['candidates'],want)
                idx = part['stop_index']
            self.assertEqual(idx,count)

    def test_narrow_true_overlap_and_three_way(self):
        x = [epoch(1,0,F('2.01')),epoch(2,F('1.99'),4)]
        middle = list(ew.slices(0,F(10),40,x,0))[1]
        self.assertEqual((middle['samples'],middle['status']), (1,'ambiguous'))
        x.append(epoch(3,2,2))
        self.assertEqual(list(ew.slices(0,F(10),40,x,0))[1]['status'],'ambiguous')

    def test_rational_boundary(self):
        x = [epoch(1,None,F('.45'),F(20,3)),epoch(2,F('.45'),None,F(20,3))]
        p = list(ew.slices(0,F(20,3),100,x,0))
        self.assertEqual([z['samples'] for z in p],[3,1,96])
        self.assertEqual(p[1]['status'],'boundary_review')

    def test_rate_precedence_and_unknown(self):
        for order in ['<','>']:
            raw = packet(20,-3,order=order)
            self.assertEqual(ew.sample_rate(raw,order),(F(20,3),'factor_multiplier'))
            override = packet(9,-3,order=order, rate100=6.25)
            self.assertEqual(ew.sample_rate(override,order),(F(25,4),'blockette100'))
        self.assertEqual(ew.classify([epoch(1,rate=None)],0,F(10),1)[0], 'rate_unknown')
        self.assertEqual(ew.classify([epoch(1,rate=F('10.000006'))],0,F(10),1)[0], 'unique')
        self.assertEqual(ew.classify([epoch(1,rate=F('10.000006'))],0,F(10),0)[0], 'rate_mismatch')


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.out = self.base/'report'

    def runcli(self, *args, good=True):
        p = subprocess.run([sys.executable, str(ROOT/'epochweave.py'),*map(str,args)],
                           capture_output=True,text=True,env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        if good:
            self.assertEqual(p.returncode,0,p.stderr)
        else:
            self.assertEqual(p.returncode,2,p.stderr)
            self.assertNotIn('Traceback',p.stderr)
        return p

    def audit(self, xml='handover.xml', wave='handover.mseed'):
        self.runcli('audit',FIX/xml,FIX/wave,'-o',self.out)
        return json.loads((self.out/'intervals.json').read_text())

    def test_closed_and_ancestral_epochs(self):
        d = self.audit()
        r = d['records'][0]
        self.assertEqual(r['samples'],100)
        self.assertEqual([(s['start_index'],s['stop_index'],s['reason']) for s in r['slices']],
             [(0,11,'one_response'),(11,20,'one_response'),(20,21,'closed_epochs_share_sample'),
              (21,30,'one_response'),(30,33,'multiple_epochs'),(33,36,'one_response'),
              (36,40,'no_epoch'),(40,48,'no_response'),(48,50,'no_epoch'),(50,66,'declared_rate_disagrees'),
              (66,71,'no_epoch'),(71,90,'one_response'),(90,100,'no_epoch')])
        with (self.out/'exceptions.csv').open() as f:
            exc = list(csv.DictReader(f))
        self.assertEqual(sum(int(v['samples']) for v in exc),100-d['sample_counts']['unique'])
        self.assertEqual(d['epochs']['n1.s1.c3']['channel_bounds'][1],None)
        self.assertEqual(d['epochs']['n1.s1.c3']['station_bounds'][1],'2024-01-01T00:00:03.500Z')
        self.runcli('select',self.out/'intervals.json',FIX/'handover.mseed','--record',0,'--slice',2,good=False)

    def test_real_bhz_and_selection(self):
        d = self.audit('anmo-bh.xml','anmo-bhz.mseed')
        self.assertEqual(d['sample_counts'],{'unique':2400})
        self.assertEqual([r['byte_offset'] for r in d['records']],[0,512,1024,1536,2048])
        self.assertEqual(d['records'][1]['record_start_utc'],'2018-01-01T00:00:05.594536Z')
        part = d['records'][0]['slices'][0]
        self.assertEqual(part['candidates'],['n1.s1.c9'])
        epoch_path = d['epochs'][part['candidates'][0]]['response_xpath']
        query = '.' + epoch_path.removeprefix('/s:FDSNStationXML')
        self.assertIsNotNone(ET.parse(FIX/'anmo-bh.xml').getroot().find(query,d['xpath_ns']))
        args = ['--record',0,'--slice',0]
        samples = list(csv.DictReader(io.StringIO(self.runcli('select',self.out/'intervals.json',FIX/'anmo-bhz.mseed',*args).stdout)))
        self.assertEqual(len(samples),223)
        self.assertEqual([int(r['value']) for r in samples[:3]],[-379,-374,-368])
        self.runcli('select',self.out/'intervals.json',FIX/'handover.mseed',*args,good=False)

    def test_real_lhz(self):
        d = self.audit('anmo-lhz.xml','anmo-lhz-record.mseed')
        self.assertEqual(d['sample_counts'],{'unique':148})
        self.assertEqual(d['records'][0]['rate_hz'],'1')

    def test_bad_input_does_not_publish_partial_results(self):
        for i,n in enumerate((0,10,180,513)):
            path = self.base/f'bad{i}.mseed'
            path.write_bytes((packet()*2)[:n])
            self.runcli('audit',FIX/'handover.xml',FIX/'handover.mseed',path,'-o',self.out,good=False)
            self.assertFalse(self.out.exists())
        leap = self.base/'leap'
        leap.write_bytes(packet(flags=16))
        self.runcli('audit',FIX/'handover.xml',leap,'-o',self.out,good=False)
        bad = self.base/'bad.xml'
        bad.write_text('<wrong/>')
        self.runcli('audit',bad,FIX/'handover.mseed','-o',self.out,good=False)

    def test_overlapping_physical_records_and_rational_header(self):
        path = self.base/'separate.mseed'
        path.write_bytes(packet(20,-3,order='<') + packet(20,-3,order='>'))
        self.runcli('audit',FIX/'handover.xml',path,'-o',self.out)
        d = json.loads((self.out/'intervals.json').read_text())
        self.assertEqual([r['rate_hz'] for r in d['records']],['20/3','20/3'])
        self.assertEqual([r['byte_offset'] for r in d['records']],[0,512])
        self.assertEqual(sum(d['sample_counts'].values()),200)
        before = (self.out/'intervals.json').read_bytes()
        self.runcli('audit',FIX/'handover.xml',path,'-o',self.out,good=False)
        self.assertEqual((self.out/'intervals.json').read_bytes(),before)

    def test_corrected_record_start(self):
        for flags,expected in ((0,'2024-01-01T00:00:00.000700Z'),(2,'2024-01-01T00:00:00Z')):
            path = self.base/f'corr{flags}.mseed'
            path.write_bytes(packet(correction=7,flags=flags))
            out = self.base/f'report{flags}'
            self.runcli('audit',FIX/'handover.xml',path,'-o',out)
            row = json.loads((out/'intervals.json').read_text())['records'][0]
            self.assertEqual(row['record_start_utc'],expected)

    def test_invalid_tolerance_cli(self):
        for invalid in ('1/0', '-2', 'NaN'):
            p = self.runcli('audit', FIX/'handover.xml', FIX/'handover.mseed',
                            '-o', self.out, '--rate-ppm', invalid, good=False)
            self.assertIn('rate', p.stderr)
            self.assertFalse(self.out.exists())

    def test_replay_rejects_changed_clock_and_identity_before_csv(self):
        from copy import deepcopy
        doc = self.audit()
        for field, value in [('rate_hz', '100'), ('nslc','XX.FORGED..BHZ'),
                             ('record_start_utc','2020-01-01T00:00:00Z'),
                             ('record', 99), ('samples', 91), ('rate_source','blockette100')]:
            altered = deepcopy(doc)
            altered['records'][0][field] = value
            audit = self.base/'changed.json'
            audit.write_text(json.dumps(altered))
            result = self.runcli('select', audit, FIX/'handover.mseed', '--record', 0, '--slice', 1, good=False)
            self.assertEqual(result.stdout, '')
        for field,value in [('stop_index',21),('first_unix_s','0'),('slice', 4),
                            ('candidates',['n1.s1.c4'])]:
            altered = deepcopy(doc)
            altered['records'][0]['slices'][1][field] = value
            audit.write_text(json.dumps(altered))
            result = self.runcli('select', audit, FIX/'handover.mseed', '--record', 0, '--slice', 1, good=False)
            self.assertEqual(result.stdout, '')

    def test_verified_rational_and_blockette100_boundary_selection(self):
        for i,(raw,rate) in enumerate(((packet(20,-3),F(20,3)), (packet(1,1,order='<',rate100=6.25),F(25,4)))):
            doc = ET.parse(FIX/'handover.xml')
            ch = doc.find('.//'+ew.NS+'Channel')
            ch.find(ew.NS+'SampleRate').text = str(float(rate))
            ch.set('endDate', '2024-01-01T00:00:00.45Z')
            second = doc.findall('.//'+ew.NS+'Channel')[1]
            second.set('startDate','2023-12-31T19:00:00.45-05:00')
            second.find(ew.NS+'SampleRate').text = str(float(rate))
            xml,wave,out = self.base/f'{i}.xml',self.base/f'{i}.ms',self.base/f'r{i}'
            doc.write(xml); wave.write_bytes(raw)
            self.runcli('audit',xml,wave,'-o',out)
            d = json.loads((out/'intervals.json').read_text())
            rows = d['records'][0]['slices']
            self.assertEqual(any(r['status']=='boundary_review' and r['start_index']==3 for r in rows),i==0)
            next_slice = next(r for r in rows if r['candidates']==['n1.s1.c2'])
            result = self.runcli('select',out/'intervals.json',wave,'--record',0,'--slice',next_slice['slice'])
            for sample in csv.DictReader(io.StringIO(result.stdout)):
                j=int(sample['sample_index'])
                self.assertEqual(F(sample['unix_seconds']),1704067200+j/rate)
                self.assertEqual(int(sample['value']),j)
            d['records'][0]['rate_hz'] = '100'
            tamper = self.base/f'changed{i}.json'
            tamper.write_text(json.dumps(d))
            result = self.runcli('select',tamper,wave,'--record',0,'--slice',next_slice['slice'],good=False)
            self.assertEqual(result.stdout,'')

    def test_explain_boundary_gap_and_parent_dates(self):
        self.audit()
        args = ['explain',self.out/'intervals.json',FIX/'handover.mseed',FIX/'handover.xml','--record',0]
        boundary = json.loads(self.runcli(*args,'--sample',20).stdout)
        self.assertEqual(boundary['status'],'boundary_review')
        self.assertEqual(boundary['index_range'],[20,21])
        self.assertEqual([ep['id'] for ep in boundary['candidates']],['n1.s1.c2','n1.s1.c3'])
        self.assertEqual(boundary['candidates'][0]['end_limited_by'],['channel'])
        gap = json.loads(self.runcli(*args,'--sample',36).stdout)
        self.assertEqual(gap['candidates'],[])
        prev, nxt = gap['nearest_previous'][0], gap['nearest_next'][0]
        self.assertEqual((prev['distance_seconds'],prev['end_limited_by']), ('1/10',['station']))
        self.assertEqual((nxt['distance_seconds'],nxt['start_limited_by']), ('2/5',['station']))
        tail = json.loads(self.runcli(*args,'--sample',99).stdout)
        self.assertEqual(tail['nearest_previous'][0]['end_limited_by'], ['network'])
        self.assertEqual(tail['nearest_next'],[])
        self.assertEqual(self.runcli(*args,'--sample',100,good=False).stdout,'')

    def test_verified_original_metadata_and_recorded_response(self):
        doc = self.audit('anmo-bh.xml','anmo-bhz.mseed')
        args = ['select',self.out/'intervals.json',FIX/'anmo-bhz.mseed','--record',4,'--slice',0,'--inventory']
        result = self.runcli(*args, FIX/'anmo-bh.xml')
        samples = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual((len(samples),samples[0]['value'],samples[-1]['value']), (467,'-500','-222'))
        self.assertEqual(self.runcli(*args,FIX/'anmo-lhz.xml',good=False).stdout,'')
        candidate = 'n1.s1.c9'
        doc['epochs'][candidate]['response_xpath'] = doc['epochs']['n1.s1.c8']['response_xpath']
        (self.out/'intervals.json').write_text(json.dumps(doc))
        result = self.runcli(*args,FIX/'anmo-bh.xml',good=False)
        self.assertIn('catalog',result.stderr)
        self.assertEqual(result.stdout,'')
