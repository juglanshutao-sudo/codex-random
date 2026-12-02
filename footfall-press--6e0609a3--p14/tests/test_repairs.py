from itertools import product
from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from manuscript import read
from repairs import diagnose
from stanza import Stanza
from test_inside import enumerate_symbol, ROOT
from test_press import command


def brute_mass(source, scheme, meters):
    """Expand every derivation and enumerate all line choices without inside/outside counts."""
    options = []
    for line, meter in zip(source["form"]["lines"], meters):
        endings = []
        for tokens, weight in enumerate_symbol(source, line["root"]):
            entries = [source["lexicon"][bank][idx] for bank, idx in tokens]
            family = entries[-1].get("rhyme")
            if family and "".join(e["stress"] for e in entries) == meter:
                endings.append((family, weight))
        options.append(endings)
    total = 0
    for choice in product(*options):
        if all((a[0] == b[0]) == (x == y)
               for a, x in zip(choice, scheme) for b, y in zip(choice, scheme)):
            total += prod(mass for _, mass in choice)
    return total


def within_one(a, b):
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long = sorted((a, b), key=len)
    return any(short == long[:k] + long[k + 1:] for k in range(len(long)))


def partition(scheme):
    return tuple(scheme.index(letter) for letter in scheme)


class DiagnosticTests(unittest.TestCase):
    def test_all_single_edit_repairs_against_brute_stanza(self):
        source = read(ROOT / "examples/tickets.json")
        source["lexicon"]["long"].append({"text": "a knell", "stress": "01", "rhyme": "ell", "weight": 2})
        source["lexicon"]["long"].append({"text": "away", "stress": "01", "rhyme": "ay", "weight": 1})
        meters = ["01", "01", "1"]
        for scheme in ["ABA", "AAB", "ABC", "AAA"]:
            source["form"] = {"scheme": scheme, "lines": [
                {"root": r, "meter": m} for r, m in zip(("line", "long", "note"), meters)]}
            stanza = Stanza(source)
            for i in range(3):
                report = diagnose(stanza, i + 1)
                actual = {(p["field"], partition(p["value"]) if p["field"] == "scheme" else p["value"]):
                          int(p["mass"]) for p in report["repairs"]}
                self.assertEqual(len(actual), len(report["repairs"]))
                expected = {}
                for size in range(1, 4):
                    for bits in product("01", repeat=size):
                        meter = "".join(bits)
                        if within_one(meters[i], meter):
                            changed = meters.copy()
                            changed[i] = meter
                            mass = brute_mass(source, scheme, changed)
                            if mass:
                                expected[("meter", meter)] = mass
                for letter in "ABCD":
                    changed = scheme[:i] + letter + scheme[i + 1:]
                    if partition(changed) != partition(scheme):
                        mass = brute_mass(source, changed, meters)
                        if mass:
                            expected[("scheme", partition(changed))] = mass
                with self.subTest(i=i, scheme=scheme):
                    self.assertEqual(actual, expected)
                    self.assertEqual(sum(int(row["line_mass"]) * int(row["other_lines_mass"])
                                         for row in report["endings"]), brute_mass(source, scheme, meters))

    def test_apply_reload_verify_and_local_false_positive(self):
        broken = ROOT/"examples/broken-meter.json"
        report = diagnose(Stanza(read(broken)), 1)
        self.assertEqual([(p["position"], p["value"], p["mass"]) for p in report["repairs"]],
                         [(2, "01", "60")])
        self.assertEqual(report["repairs"][0]["witness"], "a chime")
        # Adding a syllable admits "a low knell" locally, which cannot rhyme with line 2.
        with TemporaryDirectory() as directory:
            fixed, edition = Path(directory)/"fixed.json", Path(directory)/"edition.json"
            self.assertEqual(command("diagnose", broken, "--line", "1", "--apply", "1", "--out", fixed)[0], 0)
            self.assertEqual(Stanza(read(fixed)).mass, 60)
            self.assertEqual(command("compose", fixed, "--count", 1, "--seed", "repair", "--out", edition)[0], 0)
            self.assertIn("2 lines", command("verify", fixed, edition)[1])
            before = fixed.read_bytes()
            self.assertEqual(command("diagnose", broken, "--line", "1", "--apply", "99", "--out", fixed)[0], 2)
            self.assertEqual(fixed.read_bytes(), before)
        self.assertEqual(command("diagnose", broken, "--line", "0")[0], 2)

    def test_unlabelled_witness_and_no_single_edit(self):
        source = read(ROOT / "examples/broken-meter.json")
        source["form"]["lines"][0]["meter"] = "01"
        for word in source["lexicon"]["answer"]:
            word.pop("rhyme")
        report = diagnose(Stanza(source), 1)
        self.assertEqual(report["unlabelled_ending"]["bank"], "answer")
        self.assertEqual(report["unlabelled_ending"]["entry"], 0)
        self.assertEqual(report["repairs"], [])
