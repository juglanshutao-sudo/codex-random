import unittest

from cuepair import Cue, align


def cues(*spans):
    return [Cue(i + 1, str(i + 1), a, b, f"Line {i + 1}") for i, (a,b) in enumerate(spans)]


class Mapping(unittest.TestCase):
    def test_incompatible_segmentation_and_extra_speech(self):
        left = cues((0,1000),(2000,2500),(2500,3000),(5000,5500))
        right = cues((0,400),(420,1000),(2000,3000),(4200,4500))
        self.assertEqual([(a,b) for a,b,_ in align(left,right)],
                         [([0],[0,1]),([1,2],[2]),([],[3]),([3],[])])


import contextlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cuepair import candidates, make_report, parse, publish, select, transcript

EXAMPLES = Path(__file__).resolve().parent / "examples"


class Sources(unittest.TestCase):
    def test_parser_preserves_text_and_source_id(self):
        value = parse(b"\xef\xbb\xbf042\r\n12:00:00,001 --> 12:00:00,002\r\n <i>Go</i>  \r\nNow!\r\n")
        self.assertEqual(value, [Cue(1,"042",43200001,43200002," <i>Go</i>  \nNow!")])

    def test_parser_rejects_malformed(self):
        for raw in (b'one',b'1\n00:00:00,000 --> 00:00:00,000\nzero',b'1\n00:99:00,000 --> 00:00:00,099\nx',
                    b'1\n00:00:00,000 --> 00:00:01,000\n', b'\xff'):
            with self.subTest(raw=raw), self.assertRaises((ValueError, UnicodeError)):
                parse(raw)

    def test_empty_and_touching_are_gaps(self):
        track = cues((0,1))
        self.assertEqual(align(track,[]), [([0],[],None)])
        self.assertEqual(align([],[]), [])
        self.assertEqual(align(track,cues((1,2))), [([0],[],None),([],[0],None)])

    def test_sparse_path_against_exhaustive_chain(self):
        def oracle(edges):
            return max((e.gain + oracle([v for v in edges if v.i >= e.i+e.left_count
                                        and v.j >= e.j+e.right_count]) for e in edges), default=0)
        for shifts in product((0,1,3),repeat=3):
            left = cues((0,4),(4,8),(8,12))
            right = cues(*[(4*n+s, 4*n+s+4) for n,s in enumerate(shifts)])
            edges = list(candidates(left,right))
            path = select(edges,3,3)
            self.assertEqual(sum(e.gain for e in path),oracle(edges))

    def test_repository_example_reopens_and_preserves_every_cue(self):
        report = make_report(EXAMPLES/'en.srt',EXAMPLES/'zh.srt')
        with TemporaryDirectory() as temp:
            path = Path(temp)/'out.json'
            publish(path,report)
            reopened = json.loads(path.read_bytes())
        self.assertEqual(reopened,report)
        for lane, filename in [('left','en.srt'),('right','zh.srt')]:
            expected = parse((EXAMPLES/filename).read_bytes())
            stored = [Cue(**cue) for block in reopened['blocks'] for cue in block[lane]]
            self.assertEqual(expected,stored)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            transcript(reopened,True)
        self.assertIn('晚安',buf.getvalue())
        self.assertNotIn('porch',buf.getvalue())

    def test_atomic_publish_failure_and_collision(self):
        with TemporaryDirectory() as temp:
            p = Path(temp)/'x'
            with patch('cuepair.json.dump',side_effect=OSError('disk full')), self.assertRaises(OSError):
                publish(p,{})
            self.assertEqual(list(p.parent.iterdir()),[])
            def writer(n):
                try:
                    publish(p,{'n':n})
                    return n
                except ValueError:
                    return None
            with ThreadPoolExecutor(max_workers=8) as pool:
                winners = [n for n in pool.map(writer,range(8)) if n is not None]
            self.assertEqual(winners,[json.loads(p.read_bytes())['n']])
            self.assertEqual(list(p.parent.iterdir()),[p])


class PublishedTracks(unittest.TestCase):
    def test_initial_layout_line_and_actual_empty_cue(self):
        c = parse(b'1\n00:00:00,000 --> 00:00:01,000\n \n speech  \n\n')
        self.assertEqual(c[0].text, ' \n speech  ')
        with self.assertRaisesRegex(ValueError,'empty cue'):
            parse(b'1\n00:00:00,000 --> 00:00:01,000\n \n2\n00:00:02,000 --> 00:00:03,000\nactual')

    def test_span_mismatch_surfaces_strong_matches(self):
        with TemporaryDirectory() as temp:
            p,q = Path(temp)/'a.srt',Path(temp)/'b.srt'
            common = b'1\n00:00:00,000 --> 00:00:01,000\nmatch\n'
            p.write_bytes(common)
            q.write_bytes(common+b'\n2\n00:00:15,000 --> 00:00:16,000\nextra\n')
            report = make_report(p,q)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            transcript(report,True)
        self.assertTrue(report['warnings'])
        self.assertIn('TIME-SUPPORTED',buf.getvalue())
        self.assertIn('UNPAIRED',buf.getvalue())


class EditorPins(unittest.TestCase):
    def test_explicit_correction_and_hash_bound_reuse(self):
        p,q = EXAMPLES/'en.srt',EXAMPLES/'zh.srt'
        revised = make_report(p,q,['4:4'])
        pin, = [b for b in revised['blocks'] if b['status']=='editor-pinned']
        self.assertEqual(pin['time_iou'], 0)
        self.assertEqual([x['position'] for x in pin['left']], [4])
        with TemporaryDirectory() as temp:
            report = Path(temp)/'revised.json'
            publish(report,revised)
            self.assertEqual(make_report(p,q,pins_from=report),revised)
            with self.assertRaisesRegex(ValueError,'same original tracks'):
                make_report(q,p,pins_from=report)

    def test_manual_many_to_many_and_bounds(self):
        from cuepair import anchored
        track = cues((0,5),(3,7),(10,15))
        other = cues((1,7),(12,15))
        rows = list(anchored(track,other,['1-3:1-2']))
        self.assertEqual(rows,[([0,1,2],[0,1],750,True)])
        for pins in (['0:1'],['1:3'],['2-1:1'],['3-1:1'],['2:1','1:2'],['1-2:1','2:2']):
            with self.subTest(pins=pins), self.assertRaises(ValueError):
                list(anchored(track,other,pins))
