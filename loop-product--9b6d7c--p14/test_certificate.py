import copy
import json
import unittest
from pathlib import Path

from check_certificate import check
from loop import evaluate

ROOT = Path(__file__).resolve().parent


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((ROOT / "examples/long-loop.json").read_text())
        self.cert = evaluate(self.source)

    def test_replay_either_loop_orientation_or_starting_point(self):
        for reverse in (False, True):
            cert = copy.deepcopy(self.cert)
            w = cert["left"]["steps"][1]["walks"][-1]
            edges, verts = w["edges"], w["vertices"][:-1]
            w["edges"] = edges[1:] + edges[:1]
            w["vertices"] = verts[1:] + verts[:2]
            if reverse:
                w["vertices"].reverse()
                w["edges"].reverse()
            check(cert, self.source)

    def test_removed_closed_component(self):
        self.cert["left"]["steps"][1]["walks"].pop()
        with self.assertRaisesRegex(ValueError, "left 第 2 步 · 漏走边"):
            check(self.cert)

    def test_broken_edge(self):
        self.cert["left"]["steps"][1]["walks"][-1]["edges"][0] = "L2"
        with self.assertRaisesRegex(ValueError, "第 .* 条路线 .*不能连接"):
            check(self.cert)

    def test_bad_exponent_type_and_value(self):
        for value in (0, True):
            self.cert["left"]["steps"][1]["exponent"] = value
            with self.assertRaisesRegex(ValueError, "累计 δ 次数应为 1"):
                check(self.cert)

    def test_binding_another_problem(self):
        self.source["left"][1] = "e1"
        with self.assertRaisesRegex(ValueError, "因子与原题不符"):
            check(self.cert, self.source)

    def test_bad_compare(self):
        source = {"n": 2, "left": ["e1"], "right": []}
        cert = evaluate(source)
        cert["equal"] = True
        with self.assertRaisesRegex(ValueError, "等值判定错误"):
            check(cert)

    def test_malformed_objects(self):
        for key, value in (("walks", None), ("factor", False), ("upper", None), ("pairs", [])):
            cert = copy.deepcopy(self.cert)
            cert["left"]["steps"][1][key] = value
            with self.assertRaisesRegex(ValueError, "第 2 步"):
                check(cert)
