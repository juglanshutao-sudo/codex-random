import itertools
from fractions import Fraction
from pathlib import Path
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weigh import ItemError, MAX_RESPONSES, NAMESPACE, TEMPLATE, audit, read_item, tag

DIR = Path(__file__).resolve().parents[1]
EXAMPLE = DIR / "examples/press-check.xml"


def variant(identifiers=("a", "b", "c"), minimum=0, maximum=0, method="match_correct", key=("b",)):
    el = ET.fromstring(EXAMPLE.read_bytes())
    decl = el.find(tag("responseDeclaration"))
    correct = decl.find(tag("correctResponse"))
    correct.clear()
    for ident in key:
        ET.SubElement(correct, tag("value")).text = ident
    mapping = decl.find(tag("mapping"))
    mapping.clear()
    ET.SubElement(mapping, tag("mapEntry"), {"mapKey": identifiers[0], "mappedValue": "-0.25"})
    interaction = el.find(".//" + tag("choiceInteraction"))
    interaction.clear()
    interaction.attrib.update(responseIdentifier="RESPONSE", minChoices=str(minimum), maxChoices=str(maximum))
    for ident in identifiers:
        ET.SubElement(interaction, tag("simpleChoice"), identifier=ident).text = ident
    el.find(tag("responseProcessing")).set("template", TEMPLATE + method)
    return el


def with_data(root, show=20):
    return audit(read_item(ET.tostring(root)), show)


class Scoring(unittest.TestCase):
    def test_complete_demo(self):
        report = audit(read_item(EXAMPLE.read_bytes()), 16)
        want = ["0", "1", "1", "0.5", "0", "2", "1.5", "0", "1.5", "0", "0", "2", "0.5", "0", "0", "1"]
        self.assertEqual([row["score"] for row in report["rows"]], want)
        self.assertEqual(set(report["findings"]), {"ties_key", "distractors_positive"})

    def test_every_mask_independent_fraction_oracle(self):
        # Cross-check all selection limits on five choices against independent bitmasks.
        ids = ["a", "b", "c", "d", "e"]
        for method in ("match_correct", "map_response"):
            for lo in range(6):
                for hi in range(max(1, lo), 6):
                    root = variant(ids, lo, hi, method=method, key=("b", "d"))
                    mapping = root.find(".//" + tag("mapping"))
                    mapping.attrib.update(lowerBound="-0.15", upperBound="0.35", defaultValue="0.1")
                    report = with_data(root, 32)
                    expected = {}
                    for flags in itertools.product((False, True), repeat=5):
                        if not lo <= sum(flags) <= hi:
                            continue
                        answer = tuple(x for x, flag in zip(ids, flags) if flag)
                        if method == "match_correct":
                            score = int(answer == ("b", "d"))
                        elif answer:
                            raw = sum(Fraction("-0.25") if x == "a" else Fraction("0.1") for x in answer)
                            score = min(Fraction("0.35"), max(Fraction("-0.15"), raw))
                        else:
                            score = 0
                        expected[answer] = score
                    with self.subTest(method=method, lo=lo, hi=hi):
                        self.assertEqual(report["legal_responses"], len(expected))
                        self.assertEqual({tuple(x["choices"]): Fraction(x["score"]) for x in report["rows"]}, expected)

    def test_prefix_counts_and_empty(self):
        item = read_item(EXAMPLE.read_bytes())
        for n in (0, 1, 5, 99):
            report = audit(item, n)
            self.assertEqual(len(report["rows"]), min(n, 16))
            self.assertEqual(sum(x["count"] for x in report["score_distribution"]), 16)
        root = variant(method="map_response")
        root.find(".//" + tag("mapping")).set("lowerBound", "2")
        self.assertEqual([r["score"] for r in with_data(root)["rows"][:2]], ["0", "2"])

    def test_absent_key_and_unreachable_key(self):
        root = variant(minimum=2, maximum=2)
        report = with_data(root)
        self.assertFalse(report["key_legal"])
        self.assertEqual(report["score_distribution"][0]["count"], 3)
        root = variant(method="map_response")
        decl = root.find(tag("responseDeclaration"))
        decl.remove(decl.find(tag("correctResponse")))
        self.assertIsNone(with_data(root)["key"])

    def test_limit_stops_before_enumerating(self):
        identifiers = ["a" + str(i) for i in range(17)]
        root = variant(identifiers, key=(identifiers[0],))
        with self.assertRaisesRegex(ItemError, "131072"):
            with_data(root, 0)
        interaction = root.find(".//" + tag("choiceInteraction"))
        interaction.remove(interaction[-1])
        self.assertEqual(with_data(root, 0)["legal_responses"], MAX_RESPONSES)

    def test_off_profile_inputs(self):
        for before, after, message in [
            ('maxChoices="0"', 'maxChoices="1"', None),
            ('minChoices="0"', 'minChoices="5"', "没有合法"),
            ('mappedValue="1"', 'mappedValue="NaN"', "分值"),
            ('mappedValue="1"', 'mappedValue="1e99999999999999999999"', "分值"),
            ('identifier="poster"', 'identifier="fonts"', "重复"),
            ('mapKey="fonts"', 'mapKey="lost"', "mapKey"),
            ('identifier="RESPONSE"', 'identifier="R"', "绑定"),
            ('baseType="float"', 'baseType="integer"', "SCORE"),
            ('lowerBound="0"', 'lowerBound="3"', "下限"),
            ('<value>bleed</value>', '<value>lost</value>', "标准|correctResponse"),
            (NAMESPACE, "https://example.org/qti", "命名空间"),
            (TEMPLATE, "https://example.org/", "模板"),
            ('shuffle="false"', 'templateIdentifier="show"', "模板化"),
            ('<itemBody>', '<itemBody><textEntryInteraction/>', "一个 choice"),
            ('<?xml version="1.0" encoding="UTF-8"?>', '<!DOCTYPE X>', "DTD"),
            ("<itemBody>", "<itemBody><", "解析"),
        ]:
            with self.subTest(before=before, after=after):
                xml = EXAMPLE.read_text().replace(before, after)
                if message:
                    with self.assertRaisesRegex(ItemError, message):
                        read_item(xml.encode())
                else:
                    self.assertEqual(audit(read_item(xml.encode()), 0)["legal_responses"], 5)

    def test_cli_entry(self):
        proc = subprocess.run([sys.executable, "-B", str(DIR / "weigh.py"), str(EXAMPLE), "--show", "0", "--json"],
                              capture_output=True, text=True, check=True)
        report = json.loads(proc.stdout)
        self.assertEqual((report["legal_responses"], report["rows"]), (16, []))
        proc = subprocess.run([sys.executable, "-B", str(DIR / "weigh.py"), str(EXAMPLE), "--show", "-1"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
