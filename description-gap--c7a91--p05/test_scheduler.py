import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_optimality import oracle, trial
from formats import load_script, parse_vtt
from run import compile_plan
from scheduler import Line, free_gaps, schedule


BASE = Path(__file__).resolve().parent
SCRIPT = BASE / 'evidence/voice/map.json'


class SemanticTests(unittest.TestCase):
    def test_small_independent_oracle(self):
        for seed in range(7100, 7400):
            duration, blocks, lines = trial(seed)
            blocked = {t for a, b in blocks for t in range(a, b)}
            self.assertEqual(schedule(lines, free_gaps(duration, blocks))[1],
                             oracle(lines, blocked), seed)

    def test_overlaps_adjacent_and_exact_fit(self):
        gaps = free_gaps(12, [(3, 5), (1, 4), (5, 7), (9, 12)])
        self.assertEqual(gaps, [(0, 1), (7, 9)])
        lines = [Line('a', '原稿', 1, 9, 2, 1), Line('b', '要点', 7, 9, 2, 4)]
        takes, score, _ = schedule(lines, gaps)
        self.assertEqual([(t.line, t.start, t.end) for t in takes], [(1, 7, 9)])
        self.assertEqual(score, (4, 1, 9))

    def test_lexicographic_count_finish_and_zero_weight(self):
        lines = [Line('a', 'a', 0, 6, 6, 2), Line('b', 'b', 0, 7, 2, 1),
                 Line('c', 'c', 0, 7, 2, 1), Line('d', 'd', 0, 7, 1, 0)]
        self.assertEqual(schedule(lines, [(0, 7)])[1], (2, 3, 5))

    def test_all_protected_and_empty_script(self):
        cues = parse_vtt('WEBVTT\n\n00:00.000 --> 00:01.000\nvoice', 'voice', 1000)
        line = Line('a', 'a', 0, 1000, 1, 1)
        plan = compile_plan(1000, [line], cues)
        self.assertEqual(plan['count'], 0)
        self.assertEqual(plan['omitted'][0]['longest_alone']['length_ms'], 0)
        self.assertEqual(compile_plan(1000, [], [])['finish_ms'], 0)

    def test_vtt_identifiers_comments_short_times_settings_unicode_bom(self):
        data = '\ufeffWEBVTT test\r\n\r\nNOTE editor\r\nnotation\r\n\r\n线\r\n00:00.123 --> 00:01.234 align:start\r\n<s>原声</s>'
        cue, = parse_vtt(data, 'a', 2000)
        self.assertEqual((cue.id, cue.start, cue.end), ('线', 123, 1234))

    def test_invalid_inputs(self):
        for s in ['WEBVTT\n\n00:01.000 --> 00:02.000\na',
                  'WEBVTT\nX-TIMESTAMP-MAP=MPEGTS:100\n',
                  'WEBVTT\n00:00.000 --> 00:00.100\nabc',
                  'WEBVTT\n\n00:99.001 --> 01:30.000\nx']:
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse_vtt(s, 'x', 1000)
        doc = json.loads(SCRIPT.read_text())
        row = doc['lines'][0]
        for lines in ([row, row], [dict(row, weight=True)], [dict(row, duration_ms=-1)],
                      [dict(row, text='a\n\nb')], [dict(row, end_ms=999999)]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                load_script(json.dumps(dict(duration_ms=35000, lines=lines)))


class WorkflowTests(unittest.TestCase):
    def invoke(self, out, source=SCRIPT):
        return subprocess.run([sys.executable, str(BASE / 'run.py'), str(source), '--protect',
                               str(BASE / 'demo/dialogue.vtt'), '--protect', str(BASE / 'demo/sound.vtt'),
                               '--out', str(out)], text=True, capture_output=True)

    def test_end_to_end_roundtrip_and_output_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'my-session'
            doc = json.loads(SCRIPT.read_text())
            doc['lines'][1]['text'] = '两条路线 <桥> & -->\n汇合。'
            script = Path(tmp) / 'lines.json'
            script.write_text(json.dumps(doc), encoding='utf-8')
            self.assertEqual(self.invoke(dest, script).returncode, 0)
            plan = json.loads((dest / 'plan.json').read_text())
            self.assertEqual((plan['count'], plan['weight']), (6, 43))
            self.assertEqual({r['reason'] for r in plan['omitted']},
                             {'ordered_competition', 'protected_audio', 'window_too_short'})
            vtt = (dest / 'description.vtt').read_text()
            cues = parse_vtt(vtt, 'out', 35000)
            self.assertEqual([(c.id, c.start, c.end, html.unescape(c.text)) for c in cues],
                             [(r['cue_id'], r['start_ms'], r['end_ms'], r['text']) for r in plan['selected']])
            self.assertEqual(self.invoke(dest).returncode, 2)
            self.assertEqual((dest / 'description.vtt').read_text(), vtt)
            bad = Path(tmp) / 'bad.json'
            bad.write_text('{"lines": null}')
            self.assertEqual(self.invoke(Path(tmp) / 'broken', bad).returncode, 2)
            self.assertFalse((Path(tmp) / 'broken').exists())

    def test_demo_replay_and_pcm_durations(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'export'
            self.assertEqual(self.invoke(out).returncode, 0)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (BASE / 'evidence/demo' / file.name).read_bytes())
        rows = json.loads((BASE / 'evidence/voice/voice-measurements.json').read_text())
        actual = {r['id']: (r['pcm_frames'] * 1000 + r['sample_rate_hz'] - 1) // r['sample_rate_hz'] for r in rows}
        self.assertEqual(actual, {r['id']: r['duration_ms'] for r in json.loads(SCRIPT.read_text())['lines']})


if __name__ == '__main__':
    unittest.main()
