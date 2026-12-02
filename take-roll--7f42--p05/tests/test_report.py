import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from examples.make_day import bext, chunk, fmt, make, riff, xml

ENTRY = Path(__file__).resolve().parents[1] / 'take_roll.py'

class Reports(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.day = self.root / 'day'
        self.day.mkdir()
        self.report = self.root / 'report'

    def scan(self, status):
        p = subprocess.run([sys.executable, '-B', str(ENTRY), str(self.day), str(self.report)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, status, (p.stdout, p.stderr))

    def rows(self, name):
        with (self.report / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def write(self, *chunks):
        (self.day / 'case.wav').write_bytes(riff(*chunks))

    def test_two_recorders_wild_and_truncation(self):
        make(self.day)
        self.scan(1)
        clips = {x['file']:x for x in self.rows('clips')}
        self.assertEqual(len(clips), 4)
        a = clips['Unit A/12B-03.wav']
        self.assertEqual([a[k] for k in ('scene','take','note','frames','duration_fraction','start_sample')],
                         ['12B','03','Door, "metal" on tail','6000','1/8','1555200000'])
        tracks = [x for x in self.rows('channels') if x['file']==a['file']]
        self.assertEqual([(t['file_channel'],t['recorder_input'],t['name']) for t in tracks],
                         [('1','4','Boom'),('2','6','Lav B')])
        self.assertEqual(clips['Damaged/cut.wav']['status'], 'error')
        self.assertEqual(clips['Wild/room.wav']['status'], 'warning')
        self.assertEqual(clips['Unit B/12B-03.wav']['scene'], '12B')
        sources = self.rows('sources')
        self.assertTrue(any(x['field']=='name' and x['value']=='Boom' and 'TRACK[2]' in x['source']
                            and x['offset']=='24674' for x in sources))

    def test_conflicting_bext_and_ixml_clock_retains_both(self):
        time = b'<BEXT><BWF_TIME_REFERENCE_HIGH>0</BWF_TIME_REFERENCE_HIGH><BWF_TIME_REFERENCE_LOW>16</BWF_TIME_REFERENCE_LOW></BEXT>'
        self.write(fmt(), bext(), chunk(b'iXML', xml.replace(b'</BWFXML>', time+b'</BWFXML>')), chunk(b'data', bytes(40)))
        self.scan(0)
        self.assertEqual(self.rows('clips')[0]['start_sample'], '')
        self.assertEqual({x['value'] for x in self.rows('sources') if x['field']=='start_sample'},
                         {'1555200000','16'})
        self.assertIn('CLOCK_CONFLICT', [x['code'] for x in self.rows('diagnostics')])

    def test_ambiguous_interleave_and_partial_frame(self):
        bad = xml.replace(b'INDEX>2</INTERLEAVE', b'INDEX>1</INTERLEAVE')
        self.write(fmt(), chunk(b'iXML', bad), chunk(b'data', bytes(39)))
        self.scan(1)
        self.assertTrue(all(x['name']=='' for x in self.rows('channels')))
        self.assertEqual(self.rows('clips')[0]['frames'], '')
        self.assertIn('TRACK_COLLISION', [x['code'] for x in self.rows('diagnostics')])

    def test_malformed_xml_preserves_format(self):
        self.write(fmt(), chunk(b'iXML', b'<broken'), chunk(b'data', bytes(40)))
        self.scan(0)
        self.assertEqual(self.rows('clips')[0]['frames'], '10')
        self.assertEqual(self.rows('clips')[0]['ixml_state'], 'invalid')

    def test_publish_preserves_existing_report(self):
        self.write(fmt(), chunk(b'data', bytes(40)))
        self.scan(0)
        saved = (self.report / 'clips.csv').read_bytes()
        self.scan(2)
        self.assertEqual((self.report / 'clips.csv').read_bytes(), saved)

    def test_no_files_has_actionable_failure(self):
        self.scan(2)
        self.assertFalse(self.report.exists())

    def test_independent_ffmpeg_six_channel_export(self):
        wav = ENTRY.parent / 'examples/interop/surround.wav'
        (self.day/'surround.wav').write_bytes(wav.read_bytes())
        self.scan(0)
        clip = self.rows('clips')[0]
        self.assertEqual([clip[k] for k in ('format','channels','container_bits','valid_bits','channel_mask',
                          'frames','duration_fraction','start_sample')], ['0xfffe','6','24','24','0x0000003f','6000','1/8','216000000'])
        self.assertEqual(len(self.rows('channels')),6)
        self.assertFalse(any(x['recorder_input'] for x in self.rows('channels')))

    def test_extensible_subtype_and_extension_length_checked(self):
        raw = (ENTRY.parent/'examples/interop/surround.wav').read_bytes()
        for name, pos, value in [('float',44,b'\x03'),('short',36,b'\x02'),('overlong',36,b'\xff'),
                                 ('precision',38,b'\x20')]:
            (self.day/(name+'.wav')).write_bytes(raw[:pos]+value+raw[pos+1:])
        self.scan(1)
        self.assertTrue(all(not row['frames'] and row['status']=='error' for row in self.rows('clips')))

    def test_interrupted_scan_does_not_claim_absence(self):
        raw = riff(fmt(), chunk(b'data', bytes(40)), chunk(b'iXML', xml))
        (self.day/'cut.wav').write_bytes(raw[:-1])
        self.scan(1)
        self.assertEqual(self.rows('clips')[0]['ixml_state'],'unverified')
