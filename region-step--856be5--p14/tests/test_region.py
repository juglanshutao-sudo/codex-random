import json
from pathlib import Path
import subprocess
import sys
import unittest

from region_engine import run
from scxml_model import ModelError, parse_model


BASE = Path(__file__).resolve().parents[1]
EX = BASE / "examples"
OPEN = '<scxml xmlns="http://www.w3.org/2005/07/scxml" version="1.0">'


def model(body):
    return parse_model(OPEN + body + "</scxml>")


def replay(name, script=()):
    return run(parse_model((EX / name).read_bytes()), script)


def cli(*args):
    return subprocess.run([sys.executable, "-B", "region_step.py", *args], cwd=BASE,
                          text=True, capture_output=True)


class MacroTests(unittest.TestCase):
    def setUp(self):
        self.transcript = replay("release.scxml", ["go", "advance", "finish"])
        self.macros = self.transcript["macros"]

    def test_stable_boundaries(self):
        self.assertEqual([m["after"] for m in self.macros], [
            ["p_wait", "c_wait"], ["p_check", "c_check"], ["p_check", "c_ok"], ["published"]])
        self.assertEqual(self.transcript["status"], "completed")

    def test_both_regions_move_in_one_microstep(self):
        step = self.macros[1]["steps"][0]
        self.assertEqual(step["selected"], ["p_wait/t1", "c_wait/t1"])
        self.assertEqual(step["after"], ["p_stage", "c_load"])
        self.assertEqual([o["op"] for o in step["ops"]],
                         ["exit", "enqueue", "exit", "enqueue", "take", "enqueue", "take",
                          "enqueue", "enter", "enqueue", "enter"])

    def test_eventless_before_fifo_and_ignored_event_receipts(self):
        steps = self.macros[1]["steps"]
        expected = ["audit.caption.left", "audit.picture.left", "audit.picture.go",
                    "audit.caption.go", "picture.loaded"]
        self.assertEqual(steps[0]["queue_after"], expected)
        self.assertEqual(steps[1]["kind"], "eventless")
        self.assertEqual([s["event"] for s in steps[2:]], expected)
        self.assertTrue(all(not s["selected"] for s in steps[2:-1]))
        for step in steps[2:]:
            self.assertEqual(step["queue_before"][0], step["event"])

    def test_later_child_preempts_earlier_parent(self):
        step = self.macros[2]["steps"][0]
        self.assertEqual([c["selected_by"] for c in step["candidates"]], [["p_check"], ["c_check"]])
        self.assertEqual(step["conflicts"], [{"winner":"c_check/t1", "loser":"desk/t1",
                        "reason":"descendant-source", "shared_exit":["c_check"]}])

    def test_whole_parallel_exit_and_inherited_dedup(self):
        step = replay("release.scxml", ["go", "abort"])["macros"][-1]["steps"][0]
        self.assertEqual(step["candidates"][0]["selected_by"], ["p_check", "c_check"])
        self.assertEqual([o["state"] for o in step["ops"] if o["op"] == "exit"],
                         ["c_check", "caption", "p_check", "picture", "desk"])

    def test_region_done_before_parallel_done(self):
        self.assertEqual([s["event"] for s in self.macros[-1]["steps"]],
                         ["finish", "done.state.picture", "done.state.desk"])
        self.assertEqual(self.transcript["shutdown"], [{"op":"exit", "state":"published"}])

    def test_terminal_retains_unconsumed_external_and_internal(self):
        end = run(model('<final id="ok"><onentry><raise event="a"/></onentry>'
                        '<onexit><raise event="b"/></onexit></final>'), ["next"])
        self.assertEqual(end["unconsumed"], ["next"])
        self.assertEqual(end["pending_internal"], ["a", "b"])
        self.assertEqual(end["leaves"], ["ok"])

    def test_unrelated_conflicts_use_earlier_selecting_leaf(self):
        fragment = ('<parallel id="p"><state id="a"><transition event="x" target="f"/></state>'
                    '<state id="b"><transition event="x" target="g"/></state></parallel>'
                    '<final id="f"/><final id="g"/>')
        step = run(model(fragment), ["x"])["macros"][1]["steps"][0]
        self.assertEqual(step["after"], ["f"])
        self.assertEqual(step["conflicts"][0]["reason"], "earlier-selecting-leaf")

    def test_targetless_transition_can_coexist_with_global_exit(self):
        fragment = ('<parallel id="p"><state id="a"><transition event="x" target="f"/></state>'
                    '<state id="b"><transition event="x"><raise event="seen"/></transition></state>'
                    '</parallel><final id="f"/>')
        step = run(model(fragment), ["x"])["macros"][1]["steps"][0]
        self.assertEqual(step["selected"], ["a/t1", "b/t1"])
        self.assertEqual(step["candidates"][1]["exit_set"], [])
        self.assertEqual(step["queue_after"], ["seen"])

    def test_internal_vs_external_compound_source(self):
        for kind, expected in (("internal", ["a"]), ("external", ["p", "a"])):
            with self.subTest(kind=kind):
                m = model(f'<state id="p"><transition type="{kind}" event="x" target="b"/>'
                          '<state id="a"/><state id="b"/></state>')
                step = run(m, ["x"])["macros"][1]["steps"][0]
                self.assertEqual(step["candidates"][0]["exit_set"], expected)
                self.assertEqual(step["after"], ["b"])

    def test_deep_target_omits_ancestor_initial_action_and_fills_sibling_region(self):
        fragment = ('<state id="a"><transition event="go" target="z"/></state><parallel id="p">'
                    '<state id="l"><initial><transition target="wrong"><raise event="bad"/></transition></initial>'
                    '<state id="wrong"/><state id="z"/></state><state id="r">'
                    '<initial><transition target="r2"><raise event="good"/></transition></initial>'
                    '<state id="r1"/><state id="r2"/></state></parallel>')
        step = run(model(fragment), ["go"])["macros"][1]["steps"][0]
        self.assertEqual(step["after"], ["z", "r2"])
        self.assertEqual(step["queue_after"], ["good"])

    def test_event_descriptors_and_same_source_document_order(self):
        m = model('<state id="s"><transition event="x. a.* b" target="yes"/>'
                  '<transition event="*" target="other"/></state><final id="yes"/><final id="other"/>')
        for e in ("x", "x.y", "a", "a.b", "b.deep"):
            self.assertEqual(run(m, [e])["leaves"], ["yes"])
        for e in ("X", "big"):
            self.assertEqual(run(m, [e])["leaves"], ["other"])

    def test_w3c_null_harness_models(self):
        for number in (144, 355):
            with self.subTest(number=number):
                report = run(parse_model((BASE / f"tests/irp/test{number}.scxml").read_bytes()))
                self.assertEqual((report["status"], report["leaves"]), ("completed", ["pass"]))

    def test_limit_preserves_pending_selection(self):
        m = parse_model((EX / "livelock.scxml").read_bytes())
        r = run(m, ["unused"], 3)
        self.assertEqual((r["status"], r["unconsumed"]), ("limit", ["unused"]))
        self.assertEqual(len(r["macros"][0]["steps"]), 5)
        last = r["macros"][0]["steps"][-1]
        self.assertTrue(last["blocked"])
        self.assertEqual(last["ops"], [])
        self.assertEqual(last["selected"], ["retry/t1"])

    def test_internal_limit_does_not_consume_pending_event(self):
        m = model('<state id="s"><onentry><raise event="a"/></onentry>'
                  '<transition event="a"><raise event="a"/></transition></state>')
        r = run(m, limit=2)
        self.assertEqual(r["pending_internal"], ["a"])
        self.assertEqual(r["macros"][0]["steps"][-1]["kind"], "internal")


class ProfileTests(unittest.TestCase):
    def test_rejections_include_line_and_cause(self):
        bad = [
            ('<state id="s"><history/></state>', "history"),
            ('<state id="s"><transition cond="1"/></state>', "cond"),
            ('<state id="s"/><state id="s"/>', "duplicate"),
            ('<state id="s"><transition target="missing"/></state>', "unknown target"),
            ('<state id="s"><transition target="s t"/></state>', "unknown target"),
            ('<state id="s" initial="t"/><state id="t"/>', "proper descendant"),
            ('<state id="s"><onentry><raise event="a b"/></onentry></state>', "single event"),
            ('<state id="s"><initial><transition event="go" target="s"/></initial></state>', "target only"),
            ('<final id="done"><transition target="done"/></final>', "invalid inside"),
            ('<parallel id="empty"/>', "child states"),
            ('<state id="s"><transition event=""/></state>', "empty event"),
            ('<state id="s"><transition event="a.*.b"/></state>', "descriptor"),
            ('<state id="s">oops</state>', "unexpected text"),
            ('<state xmlns="urn:other" id="s"/>', "namespace"),
        ]
        for xml, reason in bad:
            with self.subTest(xml=xml), self.assertRaisesRegex(ModelError, rf"2:\d+.*{reason}"):
                model("\n" + xml)

    def test_malformed_dtd_and_invalid_version(self):
        for xml, token in [(OPEN, "malformed"), ("<!DOCTYPE scxml>" + OPEN, "DOCTYPE"),
                           (OPEN.replace("1.0", "0.9") + "</scxml>", "version")]:
            with self.subTest(token=token), self.assertRaisesRegex(ModelError, token):
                parse_model(xml)

    def test_restore_disjoint_targets_and_fill_remaining_region(self):
        fixture = Path("examples/paired-targets.scxml").read_text()
        trace = run(parse_model(fixture), ["restore"])
        self.assertEqual(trace["leaves"], ["inkReady", "plateReady", "quiet"])
        for bad in ("inkReady inkReady", "ink inkReady", "inkReady inkCold"):
            with self.subTest(target=bad), self.assertRaises(ModelError):
                parse_model(fixture.replace("inkReady plateReady", bad))

    def test_empty_transition_is_an_invalid_model(self):
        with self.assertRaisesRegex(ModelError, "requires event or target"):
            model('<state id="s"><transition/></state>')

    def test_script_validation(self):
        for events in ([4], ["a b"], [""]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                run(model('<state id="s"/>'), events)

    def test_cli_json_human_and_error_codes(self):
        args = ["examples/release.scxml", "--script", "examples/release.json"]
        a, b = cli(*args, "--json"), cli(*args)
        self.assertEqual((a.returncode, b.returncode), (0, 0))
        self.assertEqual(json.loads(a.stdout)["leaves"], ["published"])
        self.assertIn("preempts desk/t1", b.stdout)
        fail = cli("examples/unsupported.scxml", "--json")
        self.assertEqual(fail.returncode, 2)
        self.assertIn("3:5", json.loads(fail.stdout)["error"])
        bounded = cli("examples/livelock.scxml", "--limit", "2", "--json")
        self.assertEqual(bounded.returncode, 3)
        self.assertEqual(json.loads(bounded.stdout)["status"], "limit")


if __name__ == "__main__":
    unittest.main()
