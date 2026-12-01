import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'examples/rehearsal.musicxml'

def run(file, *args):
    return subprocess.run([sys.executable,'-B',str(HERE/'turnrest.py'),str(file),'--format','json',*args],capture_output=True,text=True)

class SystemTests(unittest.TestCase):
    def test_tied_second_voice_and_return(self):
        report=json.loads(run(SOURCE).stdout)
        self.assertEqual(report['performed_measures'],13)
        first=report['turns'][0]
        self.assertEqual((first['from'],first['to'],first['seconds'],first['result']),('2','3',0,'short'))
        self.assertIn('backward',{t['direction'] for t in report['turns']})
        self.assertTrue(report['suggestions'])
    def test_mxl_same_as_uncompressed(self):
        self.assertEqual(json.loads(run(SOURCE).stdout),json.loads(run(HERE/'examples/rehearsal.mxl').stdout))
    def test_revised_fewer_short_turns(self):
        a=json.loads(run(SOURCE).stdout)
        b=json.loads(run(HERE/'examples/revised.musicxml').stdout)
        self.assertGreater(sum(t['result']=='short' for t in a['turns']),sum(t['result']=='short' for t in b['turns']))
    def test_parity(self):
        a=json.loads(run(SOURCE,'--first-side','left').stdout)
        self.assertNotEqual(a['turns'][0]['from'],'2')
    def test_unknown_layout_has_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml=ET.parse(SOURCE)
            for p in xml.iter('print'): p.attrib={}
            file=Path(tmp)/'no-layout.xml'
            xml.write(file)
            a=json.loads(run(file).stdout)
            self.assertEqual(a['layout'],'unknown')
            self.assertGreater(len(a['boundaries']),0)
    def test_volta_fails_with_measure(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml=ET.parse(SOURCE)
            ET.SubElement(xml.find('.//barline'),'ending',number='1',type='start')
            file=Path(tmp)/'ending.xml'
            xml.write(file)
            r=run(file)
            self.assertEqual(r.returncode,2)
            self.assertIn('3',r.stderr)
            self.assertIn('ending',r.stderr)

class TimingTests(unittest.TestCase):
    def test_windows_filter_keeps_only_feasible_visits(self):
        r=run(SOURCE,'--windows-only')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual([x['visit'] for x in json.loads(r.stdout)['turns']],[12])

    def test_moving_both_breaks_removes_all_flags(self):
        rep=json.loads(run(HERE/'examples/final.musicxml').stdout)
        self.assertTrue(rep['turns'])
        self.assertEqual({x['result'] for x in rep['turns']},{'window'})

    def report_xml(self, content, *args):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'study.xml'
            p.write_text('<score-partwise><part id="P1">'+content+'</part></score-partwise>')
            return run(p,*args)

    def test_tempo_change_inside_rest_across_divisions(self):
        content="""<measure number="0" implicit="yes"><attributes><divisions>2</divisions></attributes>
        <sound tempo="60"/><note><pitch/><duration>2</duration></note>
        <note><rest/><duration>2</duration></note><sound tempo="120"/>
        <note><rest/><duration>4</duration></note></measure>
        <measure number="1"><print new-page="yes"/><attributes><divisions>3</divisions></attributes>
        <note><rest/><duration>6</duration></note><note><pitch/><duration>3</duration></note></measure>"""
        rep=json.loads(self.report_xml(content).stdout)
        t=rep['turns'][0]
        self.assertEqual((t['before_seconds'],t['after_seconds'],t['seconds']),(2,1,3))
        overridden=json.loads(self.report_xml(content,'--bpm','60').stdout)
        self.assertEqual(overridden['turns'][0]['seconds'],5)

    def test_chord_does_not_advance_cursor(self):
        content="""<measure number="1"><attributes><divisions>1</divisions></attributes>
        <note><pitch/><duration>2</duration></note><note><chord/><pitch/><duration>2</duration></note>
        <note><rest/><duration>2</duration></note></measure>
        <measure number="2"><print new-page="yes"/><note><pitch/><duration>4</duration></note></measure>"""
        rep=json.loads(self.report_xml(content,'--bpm','60').stdout)
        self.assertEqual((rep['turns'][0]['boundary_seconds'],rep['turns'][0]['seconds']),(4,2))
        self.assertEqual(self.report_xml(content).returncode,2)

    def test_shared_gap_is_not_available_twice(self):
        rows=json.loads(run(SOURCE).stdout)['turns']
        self.assertEqual([(r['result'],r['shared_turns']) for r in rows if r['visit'] in (7,8)],
                         [('short',2),('short',2)])
