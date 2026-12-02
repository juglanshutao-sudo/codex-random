"""V3 behavioral contracts, including hand-solved corridor expectations."""
from copy import deepcopy
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import random
import tempfile
import unittest

from shutterwatch.ai import Observation, decide, make_guard
from shutterwatch.engine import Session
from shutterwatch.coordination import perimeter_posts
from shutterwatch.perception import sound_field
from shutterwatch.render import frame, intel
from shutterwatch.storage import StorageError, atomic_json, load, read_payload, save
from tests.reference_model import corridor_assignment, sound_remaining

CORRIDOR = ('#############', '#...........#', '#############')


def report(source='A', tick=1, strength=12):
    return {'from': source, 'origin': [3, 1], 'target': [5, 1], 'evidence_tick': tick,
            'kind': 'coin', 'strength': strength, 'expires': tick+18,
            'deliver': tick+2, 'recipients': ['B']}


def observation(**kwargs):
    result = Observation(**kwargs)
    result.terrain = CORRIDOR
    return result


class TutorialRegression(unittest.TestCase):
    def test_extinguished_or_covered_lamp_advances_the_lesson(self):
        for command in ('use lamp0', 'cover lamp0'):
            with self.subTest(command=command):
                s = Session()
                for action in ['start 0']+['creep e']*4+['creep n']*2+[command]:
                    self.assertTrue(s.command(action).ok)
                lessons = '\n'.join(line for line in frame(s).splitlines() if line.startswith('课程'))
                self.assertNotIn('use lamp0 关闭', lessons)
                self.assertIn('灯已熄灭', lessons)
                self.assertIn('(10,6)', lessons)


class CorridorCaseContract(unittest.TestCase):
    def test_listener_moves_to_different_fresh_and_aged_posts(self):
        g = make_guard('B', (11, 1), 'w', [(11, 1)])
        goals = []
        for tick in range(3, 20):
            obs = observation(reports=[report()] if tick == 3 else [])
            decide(g, obs, lambda a, b: goals.append((tick, b)), tick)
            expected = corridor_assignment(tick)
            if expected is None:
                self.assertIsNone(g.get('case'), 'expired evidence must stop controlling navigation')
                self.assertEqual(g.get('role'), 'patrol')
            else:
                self.assertEqual(g.get('role'), expected['role'])
                self.assertEqual(g.get('post'), expected['post'])
                self.assertEqual(g['target'], [5, 1], 'evidence anchor and assigned destination are distinct')
                self.assertEqual(g['case']['expires'], expected['expires'])
        self.assertIn((3, (8, 1)), goals)
        self.assertIn((9, (10, 1)), goals)

    def test_duplicate_report_does_not_renew_expiry(self):
        g = make_guard('B', (11, 1), 'w', [(11, 1)])
        for tick in range(3, 20):
            decide(g, observation(reports=[report()]), lambda a, b: None, tick)
        self.assertIsNone(g.get('case'))
        self.assertEqual(g.get('role'), 'patrol')

    def test_new_local_sighting_replaces_borrowed_perimeter_task(self):
        g = make_guard('B', (11, 1), 'w', [(11, 1)])
        decide(g, observation(reports=[report()]), lambda a, b: None, 3)
        decide(g, observation(seen=(9, 1), visibility=30), lambda a, b: None, 4)
        self.assertEqual(g.get('role'), 'investigator')
        self.assertEqual(g['target'], [9, 1])
        self.assertEqual(g['evidence'], 'sight')
        self.assertIsNone(g.get('post'))

    def test_narrow_crossing_wins_over_open_floor_without_actor_input(self):
        grid = ('#############', '#......#....#', '#......#....#', '#...........#',
                '#......#....#', '#......#....#', '#############')
        posts = perimeter_posts(grid, (5, 3), (5, 1), 3)
        self.assertEqual(posts[0], ((7, 3), 'e'))

    def test_report_age_boundary_and_expiry_cannot_be_extended(self):
        for now, accepted in [(13, True), (14, False), (0, False)]:
            with self.subTest(now=now):
                g = make_guard('B', (11, 1), 'w', [(11, 1)])
                message = dict(report(), expires=9999)
                decide(g, observation(reports=[message]), lambda a, b: None, now)
                self.assertEqual(g['case'] is not None, accepted)
                if accepted:
                    self.assertEqual(g['case']['expires'], 19)

    def test_report_never_relays_and_completed_search_cannot_reopen(self):
        g = make_guard('B', (5, 1), 'w', [(5, 1)], team=['A', 'B', 'C'])
        for tick in range(3, 30):
            _, outgoing = decide(g, observation(reports=[report()]), lambda a, b: None, tick)
            self.assertIsNone(outgoing)
        self.assertIsNone(g['case'])
        self.assertEqual(g['assignment_count'], 1)

    def test_local_evidence_quality_assigns_one_investigator(self):
        a = make_guard('A', (3, 1), 'e', [(3, 1)], team=['A', 'B'])
        b = make_guard('B', (8, 1), 'w', [(8, 1)], team=['A', 'B'])
        reports = []
        for guard, energy in ((a, 12), (b, 8)):
            _, outgoing = decide(guard, observation(noises=[dict(pos=[5, 1], energy=energy, kind='coin')]),
                                 lambda x, y: None, 1)
            outgoing['recipients'] = ['B' if guard is a else 'A']
            reports.append(outgoing)
        decide(a, observation(reports=[reports[1]]), lambda x, y: None, 3)
        decide(b, observation(reports=[reports[0]]), lambda x, y: None, 3)
        self.assertEqual((a['role'], b['role']), ('investigator', 'perimeter'))
        self.assertEqual(b['case']['source'], 'A')
        self.assertNotEqual(b['post'], b['target'])

    def test_equal_quality_tie_and_multiple_roster_slots_are_deterministic(self):
        messages = [dict(report('C'), recipients=['B']), report('A')]
        results = []
        for ordered in (messages, list(reversed(messages))):
            g = make_guard('B', (11, 1), 'w', [(11, 1)])
            decide(g, observation(reports=ordered), lambda a, b: None, 3)
            results.append(g)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0]['case']['source'], 'A')
        grid = ('###########', '#.........#', '#.........#', '#.........#',
                '#.........#', '#.........#', '#.........#', '###########')
        posts = []
        for ident in ('B', 'C'):
            g = make_guard(ident, (8, 3), 'w', [(8, 3)])
            msg = dict(report(), target=[5, 3], origin=[5, 1], formation=['B', 'C'], recipients=['B', 'C'])
            decide(g, Observation(reports=[msg], terrain=grid), lambda a, b: None, 3)
            posts.append(g['post'])
        self.assertNotEqual(*posts)


class IndependentAcoustics(unittest.TestCase):
    def test_eighty_maps_against_bellman_ford_model(self):
        rng = random.Random(131102)
        for sample in range(80):
            rows = [['#']*7 for _ in range(7)]
            for y in range(1, 6):
                for x in range(1, 6):
                    rows[y][x] = rng.choice('..,=:v#')
            rows[1][1] = '.'
            grid = tuple(''.join(row) for row in rows)
            closed = {(x, y) for y in range(1, 6) for x in range(1, 6)
                      if grid[y][x] != '#' and (x, y) != (1, 1) and rng.random() < .12}
            doors = {f'{x},{y}': {'open': False} for x, y in closed}
            volume = rng.randrange(8, 33)
            self.assertEqual(sound_field(grid, doors, (1, 1), volume),
                             sound_remaining(grid, closed, (1, 1), volume), sample)

    def test_actual_report_transport_respects_closed_door(self):
        # A synthetic geometry fixture, not a claimed player-authored mission.
        for opened, expected in ((True, ['B']), (False, [])):
            s = Session(practice=0)
            s.command('start 0')
            definition = deepcopy(s.definition())
            definition.update(grid=list(CORRIDOR), lights=[], doors=[], consoles=[])
            s.definition = lambda: definition
            s.world.update(player=[11, 1], lights=[], smoke=[],
                doors={'6,1': dict(pos=[6, 1], id='test', open=opened, jam=0, locked=True)},
                guards=[make_guard('A', (1, 1), 'w', [(1, 1)], team=['A', 'B']),
                        make_guard('B', (11, 1), 'e', [(11, 1)], team=['A', 'B'])])
            # Player co-location with B would be sight, so perception is disabled
            # only for this acoustic fixture. The source is an external sound.
            s.guard_sees = lambda guard: False
            s._advance(1, [dict(pos=[1, 1], loudness=12, kind='coin')])
            recipients = [ident for msg in s.world['reports'] for ident in msg['recipients']]
            self.assertEqual(recipients, expected)


class InformationBoundary(unittest.TestCase):
    def traces(self, position, reverse=False):
        s = Session(practice=4)
        s.command('start 4')
        s.world['player'] = list(position)
        s.world['guards'] = [make_guard('A', (18, 6), 'n', [(18, 6), (18, 5)], team=['A', 'B']),
                             make_guard('B', (21, 6), 'e', [(21, 6), (23, 6)], team=['A', 'B'])]
        if reverse:
            s.world['guards'].reverse()
        trace = []
        for tick in range(26):
            s._advance(1, [dict(pos=[18, 5], loudness=16, kind='coin')] if tick == 0 else [])
            trace.append((deepcopy(sorted(s.world['guards'], key=lambda g: g['id'])), deepcopy(s.world['reports'])))
        self.assertGreater(s.world['stats']['assignments'], 0)
        self.assertTrue(s.active)
        return trace

    def test_eight_hidden_positions_leave_active_cooperation_identical(self):
        expected = self.traces((2, 14))
        for position in ((1, 13), (2, 13), (3, 13), (4, 13), (1, 14), (3, 14), (2, 15), (4, 15)):
            self.assertEqual(self.traces(position), expected, position)

    def test_all_observations_precede_guard_updates(self):
        self.assertEqual(self.traces((2, 14)), self.traces((2, 14), reverse=True))

    def test_intel_does_not_track_unheard_hidden_assignments(self):
        s = Session(practice=4)
        s.command('start 4')
        before = intel(s), frame(s)
        s.world['guards'][1].update(role='perimeter', post=[27, 7], target=[24, 6])
        s._visibility()
        self.assertEqual((intel(s), frame(s)), before)


class VersionBoundary(unittest.TestCase):
    def test_rules_one_is_refused_before_touching_current_session(self):
        from shutterwatch.cli import App, default_save
        from shutterwatch.legacy_v1.engine import Session as OldSession
        from shutterwatch.legacy_v1.storage import save as old_save, load as old_load
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'old.json'
            old = OldSession()
            old.command('start 0')
            old.command('creep e')
            old_save(old, path)
            original_bytes = path.read_bytes()
            current = Session()
            current.command('start 0')
            app = App(current, quiet=True)
            digest = current.digest()
            with redirect_stderr(io.StringIO()) as output:
                keep, accepted = app.execute(f'load {path}')
            self.assertTrue(keep)
            self.assertFalse(accepted)
            self.assertIn('shutterwatch.legacy_v1', output.getvalue())
            self.assertEqual(current.digest(), digest)
            self.assertEqual(path.read_bytes(), original_bytes)
            self.assertEqual(old_load(path).digest(), old.digest())
            self.assertEqual(default_save().name, 'campaign-r2.json')
            self.assertEqual(default_save(4).name, 'practice-4-r2.json')

    def test_frozen_legacy_files_match_before_change_manifest(self):
        import hashlib
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root/'evidence/v3/legacy-source-manifest.json').read_text())
        for item in manifest['files']:
            self.assertEqual(hashlib.sha256((root/item['frozen']).read_bytes()).hexdigest(), item['sha256'])


class AuthoredBranchPersistence(unittest.TestCase):
    @staticmethod
    def commands(name):
        path = Path(__file__).resolve().parents[1]/'examples'/f'{name}.commands'
        return [line for line in path.read_text().splitlines() if line and not line.startswith('#')]

    def test_queued_report_and_active_assignment_resume_exactly(self):
        commands = self.commands('cooperation-escape')
        for split_tick in (157, 159):
            with self.subTest(split_tick=split_tick), tempfile.TemporaryDirectory() as directory:
                current = Session(practice=4)
                split = 0
                for index, command in enumerate(commands):
                    self.assertTrue(current.command(command).ok)
                    if current.world['tick'] == split_tick:
                        split = index+1
                        break
                self.assertTrue(split)
                if split_tick == 157:
                    self.assertEqual(current.world['reports'][0]['deliver'], 159)
                else:
                    self.assertEqual(current.world['guards'][1]['role'], 'perimeter')
                path = Path(directory)/'active.json'
                save(current, path)
                restored = load(path)
                self.assertEqual(restored.state_dict(), current.state_dict())
                for command in commands[split:]:
                    self.assertTrue(current.command(command).ok)
                    self.assertTrue(restored.command(command).ok)
                self.assertEqual(restored.history, current.history)
                self.assertEqual(restored.digest(), current.digest())
                self.assertEqual(current.world['status'], 'retreated')
                self.assertEqual(current.world['inventory']['coin'], 5)

    def test_cooperation_branch_exposes_real_capture_and_expiry(self):
        outcomes = {}
        for name in ('cooperation-capture', 'cooperation-escape'):
            s = Session(practice=4)
            watched, aged, expired = False, False, False
            for command in self.commands(name):
                self.assertTrue(s.command(command).ok)
                b = s.world['guards'][1]
                watched |= b['mode'] == 'watch' and b['pos'] == [20, 6] and b['role'] == 'perimeter'
                aged |= b['phase'] == 'aged' and b['post'] == [15, 8]
                expired |= s.world['tick'] >= 175 and b['case'] is None
            self.assertTrue(watched, name)
            self.assertTrue(aged, name)
            outcomes[name] = s.world
            if name.endswith('escape'):
                self.assertTrue(expired)
        self.assertEqual(outcomes['cooperation-capture']['status'], 'captured')
        self.assertIn('B 在', outcomes['cooperation-capture']['reason'])
        self.assertIn('t175：B 朝 w', outcomes['cooperation-capture']['last_exposure'])
        self.assertEqual(outcomes['cooperation-escape']['status'], 'retreated')

    def test_recomputed_envelope_cannot_forge_heard_report_history(self):
        s = Session(practice=4)
        for command in self.commands('cooperation-escape'):
            s.command(command)
            if s.world['tick'] == 159:
                break
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'case.json'
            save(s, path)
            payload = read_payload(path)
            payload['actions'][-1]['public']['heard_reports'][-1]['post'] = [1, 1]
            atomic_json(path, payload)  # Attacker recomputes the outer checksum.
            with self.assertRaisesRegex(StorageError, '公开状态不一致'):
                load(path)


if __name__ == '__main__':
    unittest.main()
