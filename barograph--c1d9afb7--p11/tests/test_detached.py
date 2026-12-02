import unittest
from xml.etree import ElementTree as ET

from barograph import parse_score, pages_for, render_page

NS = {'s': 'http://www.w3.org/2000/svg'}


class DetachedCardTest(unittest.TestCase):
    def test_narrow_cards_keep_each_name_and_meter(self):
        names = ['Frame drum right', 'Frame drum left', 'Wood blocks']
        s = parse_score('title: Narrow proof\nvoices: '+' | '.join(names) +
                        '\nmeter: 4/4\ntempo: 104\n'+'1 | 1 | 1\n'*12)
        p = pages_for(s, 'a4', 35)
        for i in range(len(p.systems)):
            root = ET.fromstring(render_page(s,p,i))
            for card in root.findall('.//s:g[@class="measure"]',NS):
                labels = card.findall('s:text[@class="voice-name"]',NS)
                self.assertEqual([n.text for n in labels],names)
                self.assertIn('4/4', ''.join(card.itertext()))
                self.assertIn('104', ''.join(card.itertext()))
                for n in labels:
                    self.assertGreaterEqual(float(n.get('font-size')),2.5)
                    self.assertNotIn('textLength',n.attrib)
