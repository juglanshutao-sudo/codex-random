from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest

from chamber import Chart, Machine, ModelError
from run import read_json, record, replay


BASE = Path(__file__).resolve().parents[1]
E = BASE / "examples"
EDITOR = (E / "editor.scxml").read_bytes()


def tiny(body):
    return ('<scxml xmlns="http://www.w3.org/2005/07/scxml" version="1.0">' + body + '</scxml>').encode()


class ReplayChecks(unittest.TestCase):
    def test_shallow_deep_fork(self):
        a, b = [record(EDITOR, read_json(E / (n + ".json")))["rows"] for n in ("shallow", "deep")]
        self.assertEqual(a[:-1], b[:-1])
        self.assertEqual(a[-2]["memory"], {"recentSection": "editing", "recentPage": "proof"})
        self.assertEqual([a[-1]["active"][-1], b[-1]["active"][-1]], ["draft", "proof"])
        for row in a + b:
            self.assertFalse(set(row["active"]) & {"recentSection", "recentPage"})

    def test_first_default_order_overwrite(self):
        rows = record(EDITOR, read_json(E / "first.json"))["rows"]
        self.assertEqual([r["active"][-1] for r in rows],
                         ["shelf", "proof", "proof", "shelf", "draft", "shelf", "draft"])
        self.assertEqual([s[-1] for s in rows[1]["steps"] if s[0].endswith(".log")],
                         ["unlock desk", "first proof", "mount copy", "show marks"])
        self.assertEqual(rows[2]["steps"], [["ignored", "noise"]])
        self.assertFalse(any(s[0] == "default.log" for s in rows[-1]["steps"]))

    def test_w3c_section_315(self):
        row = record((E / "w3c-lcca.scxml").read_bytes(), ["finish"])["rows"][1]
        self.assertEqual(row["domain"], "studio")
        self.assertEqual([(s[0], s[1]) for s in row["steps"] if s[0].endswith(".log")],
                         [("exit.log", "trim"), ("exit.log", "cut"), ("transition.log", "cut"),
                          ("entry.log", "audio"), ("entry.log", "mix")])

    def test_internal_external_and_self(self):
        body = '<state id="outer"><transition event="e" target="child" type="{}"/><state id="child"><transition event="s" target="child"/></state></state>'
        for k, expected in [("internal", ["child"]), ("external", ["child", "outer"])]:
            rows = record(tiny(body.format(k)), ["e", "s"])["rows"]
            self.assertEqual([s[1] for s in rows[1]["steps"] if s[0] == "exit"], expected)
            self.assertEqual(rows[2]["steps"], [["exit", "child"], ["enter", "child"]])

    def test_nearest_state_document_order_and_descriptor(self):
        body = '<state id="A"><transition event="msg" target="A"/><state id="B"><transition event="msg.*"><log label="first"/></transition><transition event="*" target="A"/></state></state>'
        rows = record(tiny(body), ["msg", "msg.sent", "msgbox"])["rows"]
        self.assertEqual(rows[1]["steps"], [["transition.log", "B", "first"]])
        self.assertEqual(rows[1]["steps"], rows[2]["steps"])
        self.assertEqual(rows[3]["transition"]["descriptors"], ["*"])

    def test_replay_tampering(self):
        trace = record(EDITOR, ["open"])
        with redirect_stdout(StringIO()):
            replay(EDITOR, trace)
        trace["rows"][1]["active"] = ["proof"]
        with self.assertRaisesRegex(ModelError, "row 1.*active"):
            replay(EDITOR, trace)
        with self.assertRaisesRegex(ModelError, "model bytes"):
            replay(EDITOR + b' ', trace)

    def test_invalid_models(self):
        for data, clue in [
            ((E / "bad-shallow.scxml").read_bytes(), "direct child"),
            (tiny('<state id="x"/><state id="x"/>'), "duplicate id"),
            (tiny('<state id="x"><transition event="e" target="y"/></state>'), "single target"),
            (tiny('<state id="x"><transition target="x"/></state>'), "eventless"),
            (tiny('<state id="x"><parallel/></state>'), "unsupported"),
            (tiny('<state id="x" initial="y"/>'), "direct child"),
            (tiny('<state id="x"><transition event="e" cond="ok"/></state>'), "cond"),
            (b"<scxml/>", "namespace"),
        ]:
            with self.subTest(clue=clue), self.assertRaisesRegex(ModelError, clue):
                Chart(data)

    def test_invalid_events(self):
        for invalid in (None, {}, 12, [""], [None], ["a..b"]):
            with self.subTest(invalid=invalid), self.assertRaises(ModelError):
                record(EDITOR, invalid)
