import json
import random
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from itertools import combinations
from pathlib import Path

from choir import report
from rehearsal_calendar import relay_plan

ROOT = Path(__file__).resolve().parent


def decode_calendar(stream):
    """Read the serialized subset independently, enforcing RFC line boundaries."""
    lines = stream.split(b"\r\n")
    assert lines[-1] == b""
    assert all(len(line) <= 75 and b"\n" not in line and b"\r" not in line for line in lines)
    logical = []
    for line in lines[:-1]:
        text = line.decode("utf-8")
        if text.startswith(" "):
            logical[-1] += text[1:]
        else:
            logical.append(text)
    assert logical[0] == "BEGIN:VCALENDAR" and logical[-1] == "END:VCALENDAR"
    assert "VERSION:2.0" in logical
    events = []
    current = None
    for line in logical:
        key, value = line.split(":", 1)
        if line == "BEGIN:VEVENT":
            assert current is None
            current = {}
        elif line == "END:VEVENT":
            assert {"DTSTART", "DTEND", "DTSTAMP", "SUMMARY", "UID", "DESCRIPTION"} <= current.keys()
            events.append(current)
            current = None
        elif current is not None:
            assert key not in current
            if key.startswith("DT"):
                current[key] = datetime.strptime(value, "%Y%m%dT%H%M%SZ")
            elif key == "DESCRIPTION":
                escapes = {r"\n": "\n", r"\\": "\\", r"\,": ",", r"\;": ";"}
                current[key] = re.sub(r"\\.", lambda match: escapes[match[0]], value)
            else:
                current[key] = value
    assert current is None and len({e["UID"] for e in events}) == len(events)
    return events


def cli(source, *flags):
    return subprocess.run([sys.executable, "-B", ROOT / "choir.py", source, *flags], capture_output=True)


class HandoffTests(unittest.TestCase):
    def test_relay_assignment_against_exhaustive_rosters(self):
        rng = random.Random(212)
        for _ in range(200):
            q = rng.randint(1, 3)
            groups = [rng.sample("ABCDE", rng.randint(q, 5)) for _ in range(7)]
            plan = relay_plan([(i, i + 1, g) for i, g in enumerate(groups)], q)
            costs = {frozenset(roster): 0 for roster in combinations(groups[0], q)}
            for group in groups[1:]:
                nxt = {}
                for chosen in combinations(group, q):
                    current = frozenset(chosen)
                    nxt[current] = min(cost + len(current - prev) for prev, cost in costs.items())
                costs = nxt
            actual = []
            for left, right, names in plan:
                self.assertEqual(len(names), q)
                for i in range(left, right):
                    self.assertTrue(set(names) <= set(groups[i]))
                    actual.append(set(names))
            self.assertEqual(len(actual), len(groups))
            self.assertEqual(sum(len(y - x) for x, y in zip(actual, actual[1:])), min(costs.values()))

    def test_selected_calendar_readback(self):
        schedule = ROOT / "examples" / "fall.json"
        fixed = decode_calendar(cli(schedule, "--calendar", "fixed:2").stdout)
        self.assertEqual(len(fixed), 1)
        self.assertEqual(fixed[0]["DTSTART"], datetime(2026, 11, 1, 5, 30))
        self.assertEqual(fixed[0]["DTEND"], datetime(2026, 11, 1, 6, 45))
        self.assertEqual(fixed[0]["DESCRIPTION"].splitlines()[1:], ["Ana", "Chen"])
        rows = decode_calendar(cli(schedule, "--calendar", "relay:1").stdout)
        self.assertEqual([r["DESCRIPTION"].splitlines()[1:] for r in rows],
                         [["Ana", "Bea"], ["Ana", "Chen"], ["Chen", "Dee"]])
        self.assertEqual([(r["DTEND"] - r["DTSTART"]).seconds for r in rows], [4500, 3600, 900])
        self.assertEqual([r["DTEND"] for r in rows[:-1]], [r["DTSTART"] for r in rows[1:]])
        stored = decode_calendar((ROOT / "examples" / "relay.ics").read_bytes())
        self.assertEqual([r["UID"] for r in rows], [r["UID"] for r in stored])

    def test_utf8_folds_escaping_and_atomic_rejection(self):
        source = json.loads((ROOT / "examples" / "spring.json").read_bytes())
        name = "合唱" * 35 + r",;\名字"
        source["availability"][0]["person"] = name
        with tempfile.TemporaryDirectory() as scratch:
            schedule, out = Path(scratch) / "schedule.json", Path(scratch) / "chosen.ics"
            schedule.write_text(json.dumps(source))
            self.assertEqual(cli(schedule, "--calendar", "fixed:1", "-o", out).returncode, 0)
            original = out.read_bytes()
            self.assertIn(b"\r\n ", original)
            event = decode_calendar(original)[0]
            self.assertEqual(event["DESCRIPTION"].splitlines()[1:], ["Bea", name])
            for pick in ("fixed:0", "relay:2", "fixed:-1", ""):
                result = cli(schedule, "--calendar", pick, "-o", out)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(out.read_bytes(), original)

    def test_report_views_and_whole_day_gap(self):
        schedule = ROOT / "examples" / "fall.json"
        full = json.loads(cli(schedule, "--format", "json").stdout)
        compact = json.loads(cli(schedule, "--format", "json", "--windows-only").stdout)
        del full["segments"]
        self.assertEqual(full, compact)
        data = json.loads(schedule.read_bytes())
        data["availability"] = [dict(person="A", zone="Pacific/Apia", start="2011-12-30T09:00",
                                      end="2011-12-31T10:00")]
        with self.assertRaisesRegex(ValueError, "does not exist"):
            report(data)
