"""Reopen the CLI JSON and compare with independently published Retrosheet states."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from basepath import replay, transition, Unresolved

HERE = Path(__file__).resolve().parent


class OfficialGame(unittest.TestCase):
    def test_all_published_play_states(self):
        cmd = [sys.executable, str(HERE/'basepath.py'), str(HERE/'examples/DET198404100.EVA'), '--json', '--strict']
        game, = json.loads(subprocess.check_output(cmd))
        rows = [e for e in game['events'] if e['event'] != 'NP']
        with (HERE/'evidence/retrosheet-expected.csv').open(newline='') as stream:
            official = list(csv.DictReader(stream))
        self.assertEqual(len(rows), len(official))
        for actual, expected in zip(rows, official):
            with self.subTest(line=actual['line']):
                self.assertEqual((actual['event'], actual['batter']), (expected['event'], expected['batter']))
                self.assertEqual([actual['inning'], actual['side']], [int(expected['inning']), int(expected['vis_home'])])
                for key, suffix in [('before', 'pre'), ('after', 'post')]:
                    bases = {b:expected[f'br{b}_{suffix}'] for b in '123' if expected[f'br{b}_{suffix}']}
                    self.assertEqual(actual[key], {'outs': int(expected['outs_'+suffix]), 'bases': bases})
                scores = [expected['run'+s] for s in ('_b','1','2','3') if expected['run'+s]]
                self.assertCountEqual(actual['scored'], scores)
        self.assertEqual(game['observed_runs'], [1,5])
        self.assertEqual([r['line'] for r in game['runs']], [54,59,59,59,65,80])
        self.assertEqual(len(game['halves']), 17)
        print(f"Verified {len(rows)} published plays, including every runner ID before/after, every out and all 6 runs.")


class Boundaries(unittest.TestCase):
    def test_simultaneous_double_uses_original_runners(self):
        bases, outs, scores, _ = transition({'1':'a','2':'b','3':'c'}, 0, 'd', 'D8.1-3;2-H;3-H')
        self.assertEqual((bases,outs,sorted(scores)), ({'2':'d','3':'a'},0,['b','c']))

    def test_cannot_pass_a_runner_who_holds(self):
        for event in ("S.1-3", "S.1-H", "HR.2-3"):
            with self.subTest(event=event), self.assertRaisesRegex(Unresolved, "passes"):
                transition({"1": "trail", "2": "lead"}, 0, "bat", event)
        self.assertEqual(transition({"1":"trail","2":"lead"}, 0, "bat", "S.1-3;2-H")[2], ["lead"])

    def test_physical_source_line_after_multiline_comment(self):
        report, = replay(io.StringIO('id,G\ncom,"first\nsecond"\nplay,1,0,p,,,HR\n'))
        self.assertEqual(report["runs"][0]["line"], 4)

    def test_walk_with_gap(self):
        bases, _, scores, _ = transition({'1':'a','3':'c'},0,'b','W')
        self.assertEqual((bases,scores), ({'1':'b','2':'a','3':'c'},[]))

    def test_collision_and_error_dont_mutate_original_snapshot(self):
        bases = {'1':'a','2':'b'}
        for event in ('S7', 'D8.2X3(5E4)', 'S7.3-H', 'S7.1-3;1-H', '9/FDP'):
            with self.subTest(event=event), self.assertRaises(Unresolved):
                transition(bases, 0, 'c', event)
        self.assertEqual(bases, {'1':'a','2':'b'})

    def test_cut_new_half_multigame_and_open_end(self):
        report = replay(io.StringIO('id,A\nplay,1,0,r,,,W\nplay,1,0,b,,,UNKNOWN\nplay,1,0,c,,,HR\n'
                                    'play,1,1,d,,,HR\nid,B\nplay,1,0,e,,,T\n'))
        self.assertEqual([e['status'] for e in report[0]['events']], ['ok','cut','skipped','ok'])
        self.assertEqual(report[0]['events'][2]['blocked_at'],3)
        self.assertEqual(report[0]['observed_runs'],[0,1])
        self.assertEqual(report[1]['events'][0]['before']['bases'],{})
        self.assertEqual(report[1]['halves'][0]['status'],'open')

    def test_third_out_and_run_together_requires_review(self):
        with self.assertRaisesRegex(Unresolved,'timing or force'):
            transition({'3':'a'},2,'b','8/F8.3-H')

    def test_pr_and_placed_runner_identity(self):
        g, = replay(io.StringIO('id,G\nstart,a,"Smith, A",0,1,8\nplay,1,0,a,,,S\n'
                                'sub,p,"New, P",0,1,12\nplay,1,0,b,,,HR.1-H\n'
                                'radj,q,2\nplay,1,1,c,,,D.2-H\n'))
        self.assertEqual([e['before']['bases'] for e in g['events']], [{},{'1':'p'},{'2':'q'}])
        self.assertEqual(g['observed_runs'],[2,1])

    def test_scoring_trails_keep_pitch_runner_identity_and_source(self):
        from basepath import scoring_rows
        games = replay(io.StringIO('id,G\nstart,a,Smith,0,1,8\nplay,1,0,a,,,S\n'
                                   'sub,p,New,0,1,12\nplay,1,0,b,,,HR\nradj,q,2\nplay,1,1,c,,,D.2-H\n'))
        rows = list(scoring_rows(games))
        self.assertEqual([(r["line"], r["runner"]) for r in rows if r["scorer"] == "p"],
                         [(3, "a"), (4, "p"), (5, "p")])
        self.assertEqual([(r["line"], r["from"], r["to"]) for r in rows if r["scorer"] == "q"],
                         [(6, "placed", "2"), (7, "2", "H")])
        self.assertEqual(sum(r["to"] == "H" for r in rows), 3)

    def test_safe_extra_base_and_two_outs(self):
        bases, outs, scores, _ = transition({'2':'a'},0,'b','S7.2-H;B-2')
        self.assertEqual((bases,outs,scores),({'2':'b'},0,['a']))
        self.assertEqual(transition({'1':'a'},0,'b','K.1X2(26)')[1],2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
