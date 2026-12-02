from fractions import Fraction
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from xml.etree import ElementTree as ET

from score import parse_pitch
from solver import Weights, ranked
from test_fretwalk import brute


class EditorWorkflow(unittest.TestCase):
    def cli(self, score, *options):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("fretwalk.py")),
                               "-", *options], text=True, input=score, capture_output=True)

    def test_pins_keep_exact_constrained_rank(self):
        tuning = (60, 60)
        for pitches in itertools.product((60, 62, 63), repeat=3):
            truth = brute(pitches, tuning, 3, 3, Weights())
            for s in (1, 2):
                subset = sorted(v for k, v in truth.items() if k[1] == s)[:4]
                routes = ranked(pitches, tuning, 3, 3, Weights(), 4, [None, s, None])
                self.assertEqual([v for v, _ in routes], subset)
                self.assertTrue(all(route[1].string == s for _, route in routes))

    def test_reopen_chosen_route_and_durations(self):
        phrase = "C4 D4 E4@1:1/3 | R:2/3 Bb3:3/2 G4:1/2"
        base = self.cli(phrase, "--format", "json")
        self.assertEqual(base.returncode, 0, base.stderr)
        second = json.loads(base.stdout)["routes"][1]["events"]
        self.assertEqual(second[2]["pinned_string"], 1)
        result = self.cli(phrase, "--format", "musicxml", "--pick", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        root = ET.fromstring(result.stdout)
        self.assertEqual(root.findtext(".//staff-lines"), "6")
        self.assertEqual([m.get("number") for m in root.findall(".//measure")], ["1", "2"])
        reopened = []
        for measure in root.findall(".//measure"):
            for element in measure:
                if element.tag == "attributes":
                    divisions = int(element.findtext("divisions"))
                else:
                    duration = Fraction(int(element.findtext("duration")), divisions)
                    pitch = element.find("pitch")
                    value = None if pitch is None else (
                        parse_pitch(pitch.findtext("step")+pitch.findtext("octave"))
                        + int(pitch.findtext("alter", "0")))
                    string = element.findtext(".//string")
                    reopened.append((value, duration, int(string) if string else None,
                                     int(element.findtext(".//fret")) if string else None))
        self.assertEqual(reopened, [(e["midi"], Fraction(e["beats"]), e.get("string"), e.get("fret"))
                                    for e in second])
        self.assertEqual(root.findtext(".//time-modification/actual-notes"), "3")
        self.assertIsNotNone(root.find(".//dot"))
        self.assertIsNotNone(root.find(".//pitch[step='B'][alter='-1']"))

    def test_unavailable_route_and_string(self):
        for phrase, args, message in (
            ("C4@7", [], "requested string 7"), ("E2@1", [], "requested string 1"),
            ("R@2 E4", [], "pin a pitched note"),
            ("E4", ["--format","musicxml","--frets","0","--pick","2"], "only 1"),
            ("C-1", ["--format","musicxml","--tuning","C-1"], "octaves 0..9")):
            result = self.cli(phrase, *args)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertIn(message, result.stderr)
