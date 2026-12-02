from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from shutterwatch.ai import Observation, decide, make_guard
from shutterwatch.content import CATALOG, validate_catalog
from shutterwatch.engine import Session
from shutterwatch.perception import in_cone, line_of_sight, navigation, sound_field
from shutterwatch.render import frame, inspect
from shutterwatch.storage import StorageError, atomic_json, export, load, read_payload, save, verify


def playing(number=0):
    session = Session(practice=number)
    assert session.command(f"start {number}").ok
    return session


class Sensing(unittest.TestCase):
    def test_cone_geometry(self):
        self.assertTrue(in_cone((4, 4), "e", (7, 7), 5))
        self.assertFalse(in_cone((4, 4), "e", (6, 7), 5))
        self.assertFalse(in_cone((4, 4), "e", (3, 4), 5))
        self.assertFalse(in_cone((4, 4), "e", (10, 4), 5))

    def test_closed_door_face_visible_but_beyond_hidden(self):
        grid = ["#######", "#.....#", "#######"]
        doors = {"3,1": {"open": False}}
        self.assertTrue(line_of_sight(grid, doors, (1, 1), (3, 1)))
        self.assertFalse(line_of_sight(grid, doors, (1, 1), (4, 1)))
        doors["3,1"]["open"] = True
        self.assertTrue(line_of_sight(grid, doors, (1, 1), (4, 1)))

    def test_sound_takes_weighted_route_around_wall(self):
        grid = ["#######", "#..#..#", "#.....#", "#######"]
        field = sound_field(grid, {}, (2, 1), 11)
        self.assertEqual(field[(4, 1)], 3)
        self.assertNotIn((3, 1), field)

    def test_metal_carries_sound_carpet_absorbs(self):
        metal = sound_field(["#######", "#=====#", "#######"], {}, (1, 1), 8)
        carpet = sound_field(["#######", "#,,,,,#", "#######"], {}, (1, 1), 8)
        self.assertEqual(metal[(5, 1)], 4)
        self.assertNotIn((3, 1), carpet)

    def test_covering_light_changes_detection(self):
        s = playing()
        g = s.world["guards"][0]
        g.update(pos=[12, 2], facing="e")
        s.world["player"] = [16, 2]
        self.assertTrue(s.guard_sees(g))
        s.world["lights"][1]["covered"] = True
        self.assertFalse(s.guard_sees(g))

    def test_smoke_occludes_between_two_outside_actors(self):
        s = playing()
        g = s.world["guards"][0]
        g.update(pos=[12, 2], facing="e")
        s.world["player"] = [17, 2]
        self.assertTrue(s.guard_sees(g))
        s.world["smoke"] = [dict(pos=[14, 2], radius=1, until=10)]
        self.assertFalse(s.guard_sees(g))


class Knowledge(unittest.TestCase):
    def test_actual_engine_local_report_is_delayed_and_bounded(self):
        s = playing(4)
        s.world["player"] = [15, 14]
        s.world["guards"] = [make_guard("A", (12, 12), "e", [(12, 12), (13, 12)]),
                              make_guard("B", (17, 12), "e", [(17, 12), (18, 12)]),
                              make_guard("C", (27, 2), "e", [(27, 2), (26, 2)])]
        self.assertTrue(s.command("throw 13 12").ok)
        self.assertEqual(len(s.world["reports"]), 1)
        self.assertEqual(s.world["reports"][0]["recipients"], ["B"])
        self.assertEqual(s.world["reports"][0]["deliver"], 3)
        self.assertIsNone(s.world["guards"][1]["target"])
        self.assertTrue(s.command("wait 2").ok)
        self.assertEqual(s.world["guards"][1]["target"], [13, 12])
        self.assertEqual(s.world["guards"][1]["evidence"], "report:A")
        self.assertIsNone(s.world["guards"][2]["target"])

    def test_unobserved_player_position_does_not_change_ai(self):
        a, b = playing(), playing()
        a.world["player"], b.world["player"] = [1, 8], [2, 9]
        self.assertTrue(a.command("wait 18").ok)
        self.assertTrue(b.command("wait 18").ok)
        self.assertEqual(a.world["guards"], b.world["guards"])
        self.assertEqual(a.world["reports"], b.world["reports"])

    def test_noise_nav_target_is_source_not_player(self):
        g = make_guard("A", (1, 1), "s", [(1, 1), (1, 3)])
        targets = []
        decide(g, Observation(noises=[dict(pos=[4, 1], energy=8, kind="coin")]),
               lambda origin, target: targets.append(target), 2)
        self.assertEqual(g["target"], [4, 1])
        self.assertEqual(g["mode"], "investigate")
        self.assertLess(g["suspicion"], 100)
        self.assertEqual(targets, [(4, 1)])

    def test_report_remembers_dated_coordinate(self):
        g = make_guard("B", (1, 1), "s", [(1, 1), (1, 3)])
        report = dict(**{"from": "A"}, target=[5, 1], evidence_tick=1)
        decide(g, Observation(reports=[report]), lambda a, b: None, 3)
        self.assertEqual(g["target"], [5, 1])
        self.assertEqual(g["evidence_tick"], 1)
        decide(g, Observation(), lambda a, b: None, 4)
        self.assertEqual(g["target"], [5, 1])

    def test_obsolete_report_is_ignored(self):
        g = make_guard("B", (1, 1), "s", [(1, 1), (1, 3)])
        decide(g, Observation(reports=[dict(**{"from": "A"}, target=[5, 1], evidence_tick=1)]), lambda a, b: None, 20)
        self.assertIsNone(g["target"])

    def test_investigation_search_then_patrol_recovery(self):
        g = make_guard("A", (1, 1), "s", [(1, 1), (1, 3)])
        decide(g, Observation(noises=[dict(pos=[1, 1], energy=10)]), lambda a, b: None, 1)
        for tick in range(2, 35):
            decide(g, Observation(), lambda a, b: None, tick)
        self.assertEqual(g["mode"], "patrol")
        self.assertEqual(g["suspicion"], 0)

    def test_hidden_guard_has_no_live_map_marker(self):
        s = playing()
        before = frame(s)
        s.world["guards"][0]["pos"] = [19, 1]
        s._visibility()
        self.assertEqual(s.public_summary()["visible_guards"], [])
        self.assertEqual(frame(s), before)

    def test_hidden_door_does_not_leak_live_state(self):
        s = playing(4)
        before = frame(s)
        s.world["doors"]["20,6"]["open"] = True
        s._visibility()
        self.assertEqual(frame(s), before)
        self.assertIn("最后已知关闭", inspect(s, 20, 6))


class CampaignRules(unittest.TestCase):
    def test_explicit_east_id_precedes_direction_alias(self):
        s = playing(2)
        s.world["player"] = [24, 5]
        self.assertTrue(s.command("use east").ok)
        self.assertTrue(s.world["doors"]["24,4"]["open"])

    def test_smoke_has_eight_ticks_after_deployment(self):
        s = playing()
        self.assertTrue(s.command("smoke").ok)
        self.assertEqual(s.world["inventory"]["smoke"], 1)
        s.command("wait 7")
        self.assertEqual(len(s.world["smoke"]), 1)
        s.command("wait 1")
        self.assertFalse(s.world["smoke"])

    def test_wedge_costs_four_guard_pushes_then_open(self):
        s = playing()
        s.world["player"] = [9, 6]
        self.assertTrue(s.command("jam annex").ok)
        self.assertEqual(s.world["inventory"]["wedge"], 1)
        s.world["player"] = [13, 8]
        s.world["guards"] = [make_guard("A", (9, 6), "e", [(9, 6), (11, 6)])]
        s.command("wait 7")
        self.assertEqual(s.world["doors"]["10,6"]["jam"], 0)
        self.assertFalse(s.world["doors"]["10,6"]["open"])
        s.command("wait 2")
        self.assertTrue(s.world["doors"]["10,6"]["open"])

    def test_all_eight_authored_maps_and_targets_connected(self):
        self.assertTrue(validate_catalog())
        self.assertEqual(len(CATALOG), 8)
        for m in CATALOG:
            doors = {f"{d['pos'][0]},{d['pos'][1]}": dict(d, locked=False) for d in m["doors"]}
            for target in m["objects"]+m["consoles"]+m["exits"]:
                if target["pos"] == m["start"]:
                    continue
                self.assertIsNotNone(navigation(m["grid"], doors, target["pos"], m["start"]), (m["id"], target))

    def test_invalid_commands_are_atomic_and_cost_no_time(self):
        s = playing()
        digest, history = s.digest(), deepcopy(s.history)
        for command in ("wait -1", "throw 100 0", "take unknown", "use unknown", "buy coin", "start 7", "run invalid"):
            self.assertFalse(s.command(command).ok, command)
            self.assertEqual(s.digest(), digest, command)
            self.assertEqual(s.history, history, command)

    def test_retreat_spends_stock_but_restart_rewinds_entry(self):
        s = Session()
        s.command("start 0")
        s.command("smoke")
        s.command("retreat")
        self.assertEqual(s.campaign["stock"]["smoke"], 1)
        self.assertEqual(s.available(), [0])
        self.assertTrue(s.command("restart").ok)
        self.assertEqual(s.world["inventory"]["smoke"], 2)
        self.assertEqual(s.campaign["outcomes"], [])

    def test_heavy_ledger_forbids_vent_until_dropped(self):
        s = playing(6)
        s.world["player"] = [9, 13]
        s.world["objects"][0]["carried"] = True
        self.assertFalse(s.command("creep w").ok)
        self.assertTrue(s.command("drop ledger").ok)
        self.assertTrue(s.command("creep w").ok)

    def test_deadline_and_prepared_alternative_exit(self):
        s = playing(5)
        s.world["tick"] = 179
        self.assertIn("来不及", s._exit_ready(s.definition()["exits"][0]))
        s.command("wait")
        self.assertEqual(s.world["status"], "failed")
        other = playing(5)
        other.world["flags"].append("emergency")
        other.world["tick"] = 179
        other.command("wait")
        self.assertTrue(other.active)
        self.assertIsNone(other.world["deadline"])

    def test_cannot_extract_without_main_evidence(self):
        s = playing()
        self.assertFalse(s.command("extract").ok)
        self.assertTrue(s.active)

    def test_powered_exit_requires_shared_circuit(self):
        s = playing(3)
        s.world["circuits"]["grid"] = False
        self.assertIn("供电", s._exit_ready(s.definition()["exits"][0]))

    def test_powered_door_waits_for_occupied_threshold(self):
        s = playing(3)
        s.world["player"] = [6, 12]
        s.world["doors"]["13,5"]["open"] = True
        s.world["guards"][0].update(pos=[13, 5], next_move=100)
        self.assertTrue(s.command("use grid-west").ok)
        self.assertTrue(s.world["doors"]["13,5"]["open"])
        s.world["guards"][0]["pos"] = [14, 5]
        s.command("wait")
        self.assertFalse(s.world["doors"]["13,5"]["open"])


class Persistence(unittest.TestCase):
    def make_session(self):
        s = Session()
        for command in ("start 0", "creep e", "creep n", "wait 2", "stance walk", "peek e"):
            self.assertTrue(s.command(command).ok)
        return s

    def test_no_save_mode_stays_no_save_after_explicit_load(self):
        from shutterwatch.cli import App
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"Example.json"
            save(self.make_session(), path)
            before = path.read_bytes()
            app = App(Session(), save_path=None, quiet=True)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(app.execute(f"load {path}"), (True, True))
                self.assertEqual(app.execute("wait"), (True, True))
            self.assertIsNone(app.save_path)
            self.assertEqual(path.read_bytes(), before)

    def test_save_reopen_then_same_commands_same_digest(self):
        a = self.make_session()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"save.json"
            save(a, path)
            b = load(path)
        self.assertEqual(a.digest(), b.digest())
        for command in ("creep s", "creep e", "wait", "smoke"):
            self.assertTrue(a.command(command).ok)
            self.assertTrue(b.command(command).ok)
            self.assertEqual(a.digest(), b.digest())

    def test_backup_preserves_previous_complete_state(self):
        s = self.make_session()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"save.json"
            save(s, path)
            previous = s.digest()
            s.command("wait")
            save(s, path)
            self.assertEqual(load(path.with_suffix(".json.bak")).digest(), previous)

    def test_replay_checks_action_digest_and_public_map(self):
        s = self.make_session()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"replay.json"
            export(s, path)
            result, frames = verify(path, collect_frames=True)
            self.assertEqual(result.digest(), s.digest())
            self.assertEqual(len(frames), len(s.history)+1)
            data = read_payload(path)
            data["actions"][2]["command"] = "creep s"
            atomic_json(path, data)
            with self.assertRaisesRegex(StorageError, "状态不一致"):
                verify(path)
            export(s, path)
            data = read_payload(path)
            data["actions"][1]["public"]["map"][0] = "tampered visible map"
            atomic_json(path, data)
            with self.assertRaisesRegex(StorageError, "可见地图"):
                verify(path)

    def test_corruption_rejected_before_state_load(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"save.json"
            save(self.make_session(), path)
            data = json.loads(path.read_text())
            data["sha256"] = "0"*64
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(StorageError, "完整性"):
                load(path)
            path.write_text("{truncated")
            with self.assertRaises(StorageError):
                load(path)


if __name__ == "__main__":
    unittest.main()
