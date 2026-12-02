import csv
import json
from importlib.util import find_spec
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
from bell import build
from test_bell import sample

class InterchangeTest(unittest.TestCase):
    def test_xml_character_boundaries(self):
        for char in ('\0','\t','\r','\n','\x1f','\ud800','\udfff','\ufffe','\uffff'):
            for target in ('title','section','voice','motif','reference'):
                with self.subTest(char=ascii(char),target=target),tempfile.TemporaryDirectory() as tmp:
                    d=sample()
                    label='a'+char+'b'
                    if target=='title':
                        d['title']=label
                    elif target=='section':
                        d['sections'][0]['name']=label
                    elif target=='voice':
                        d['voices'][0]['name']=label
                    elif target=='motif':
                        d['motifs'][label]=d['motifs']['spire']
                    else:
                        d['sections'][0]['motif']=label
                    f=Path(tmp)/'input.json'
                    f.write_text(json.dumps(d))
                    out=Path(tmp)/'out'
                    with self.assertRaises(ValueError):
                        build(f,out)
                    self.assertFalse(out.exists())

    def test_accept_xml_ranges_and_escape(self):
        d=sample()
        title='谱 <&> \ud7ff\ue000\ufffd\U00010000\U0001fffe\U0010ffff'
        d['title']=title
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'in'
            f.write_text(json.dumps(d))
            out=Path(tmp)/'bundle'
            build(f,out)
            self.assertIn(title,[n.text for n in ET.parse(out/'score.svg').getroot()])
            self.assertEqual(ET.parse(out/'score.musicxml').findtext('work/work-title'),title)

    def test_cross_bar_ties_transpose_and_tuplets(self):
        d=sample()
        d.update(tonic=11,scale=[0,2,4,5,7,9,11],triad=[0,4,7])
        d['motifs']={'a':[[None,'1/3'],[0,5],[1,1],[None,'2/3']]}
        d['sections']=[{'name':'A','motif':'a'}]
        d['voices']=d['voices'][:2]
        d['voices'][1].update(positions=[1],range=[0,40])
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'in'
            f.write_text(json.dumps(d))
            out=Path(tmp)/'bundle'
            build(f,out)
            part=ET.parse(out/'score.musicxml').find('part')
            measures=part.findall('measure')
            self.assertEqual([sum(int(x.text) for x in m.findall('note/duration')) for m in measures],[1920,1440])
            self.assertEqual([x.get('type') for x in part.findall('.//tie')],['start','stop'])
            self.assertEqual([int(x.text) for x in part.findall('.//octave-change')],[-1])
            self.assertEqual(part.findtext('.//note/time-modification/actual-notes'),'3')

            if find_spec('music21'):
                from verify.read_score import check
                check(out)

    @unittest.skipUnless(find_spec('music21'),'optional external notation reader')
    def test_transposing_registers_in_one_bar(self):
        from verify.read_score import check
        for pattern in ([0,1,0],[1,0,1],[0,110,0]):
            d=sample()
            d.update(tonic=11, scale=list(range(12)),triad=[0,4,7])
            d['motifs']={'a':[[p,1] for p in pattern]}
            d['sections']=[{'name':'A','motif':'a'}]
            d['voices']=d['voices'][:2]
            d['voices'][1].update(range=[0,127],positions=[1])
            with tempfile.TemporaryDirectory() as tmp:
                f=Path(tmp)/'in.json'
                f.write_text(json.dumps(d))
                out=Path(tmp)/'score'
                build(f,out)
                check(out)
