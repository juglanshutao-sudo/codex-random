import itertools
import unittest
from formats import parse_vtt
from scheduler import Line, schedule

class RevisionTests(unittest.TestCase):
    def test_separator_runs(self):
        for gap in ('\n\n','\n\n\n','\n \n\t\n'):
            text = gap.join(['WEBVTT','a\n00:00.000 --> 00:01.000\none','00:01.000 --> 00:02.000\ntwo'])
            self.assertEqual([(c.start,c.end) for c in parse_vtt(text,'voice',3000)], [(0,1000),(1000,2000)])

    def test_hidden_timing_rejected(self):
        for head in ['00:00.000 --> 00:01.000\nfirst','NOTE comment','STYLE','REGION']:
            with self.subTest(head=head), self.assertRaisesRegex(ValueError,'voice'):
                parse_vtt('WEBVTT\n\n'+head+'\n00:01.000 --> 00:03.000\nsecond','voice',3000)

    def test_required_lines_against_integer_oracle(self):
        lines=[Line('a','a',0,5,4,8),Line('b','b',0,4,2,1),
               Line('c','c',2,8,3,6),Line('d','d',5,8,2,2)]
        for size in range(5):
            for must in itertools.combinations('abcd',size):
                scores=[]
                def search(i,end,weight,count):
                    if i==len(lines):
                        scores.append((weight,count,-end))
                        return
                    line=lines[i]
                    if line.id not in must:
                        search(i+1,end,weight,count)
                    for start in range(max(end,line.start),line.end-line.duration+1):
                        if start < 5 and start+line.duration > 4:
                            continue
                        search(i+1,start+line.duration,weight+line.weight,count+1)
                # A one-tick protected interval occupies [4,5).
                search(0,0,0,0)
                if scores:
                    takes,score,_=schedule(lines,[(0,4),(5,8)],must)
                    self.assertLessEqual(set(must),{lines[t.line].id for t in takes})
                    self.assertEqual((score[0],score[1],-score[2]), max(scores))
                else:
                    with self.assertRaises(ValueError):
                        schedule(lines,[(0,4),(5,8)],must)
