"""Consume only a serialized transition table, with no compiler calls during replay."""
import itertools
import json
import unittest

from mill import Machine, MillError, Rule
from token_mill import machine_table, compact_table


def replay(table, text, show_skipped):
    actions = {row["name"]: row["skip"] for row in table["rules"]}
    cols = {x: i for i, group in enumerate(table["classes"])
            for lo, hi in group for x in range(lo, hi + 1)}
    out = []
    pos = 0
    while pos < len(text):
        state = table["start"]
        best = None
        for cursor in range(pos, len(text)):
            state = table["states"][state]["next"][cols[ord(text[cursor])]]
            if state == table["dead"]:
                break
            accept = table["states"][state]["accepts"]
            if accept:
                best = (cursor+1, accept[0])
        if best is None:
            return ("error", pos)
        end, name = best
        if show_skipped or not actions[name]:
            out.append((pos,end,name,text[pos:end],actions[name]))
        pos = end
    return out


class ExportTests(unittest.TestCase):
    def test_serialized_table_preserves_scanning(self):
        machine = Machine([Rule("A","a"),Rule("ABX","abx"),Rule("B","b"),Rule("WS"," +",True)])
        table = json.loads(json.dumps(machine_table(machine)))
        for n in range(5):
            for chars in itertools.product("abx !",repeat=n):
                text = "".join(chars)
                for skipped in (False, True):
                    try:
                        ref = [(r["start"],r["end"],r["rule"],r["text"],r["skip"])
                               for r in machine.scan(text,show_skipped=skipped)]
                    except MillError as error:
                        ref = ("error",error.detail["offset"])
                    self.assertEqual(replay(table,text,skipped),ref)


    def test_compaction_preserves_full_acceptance_and_failures(self):
        machine = Machine([Rule("END","(ab|cb|db)e"),Rule("ALT","(ab|cb|db)e"),Rule("WS"," +",True)])
        full = machine_table(machine)
        tiny = compact_table(full)
        self.assertLess(len(tiny["states"]),len(full["states"]))
        self.assertEqual(tiny,compact_table(tiny))
        self.assertTrue(any(s["accepts"] == ["END","ALT"] for s in tiny["states"]))
        for n in range(5):
            for seq in itertools.product("abcde ", repeat=n):
                text = "".join(seq)
                self.assertEqual(replay(full,text,True),replay(tiny,text,True))
