from collections import deque
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ripples


class EncodingTests(unittest.TestCase):
    def test_original_byte_offsets_old_and_new_bom_crlf_multibyte(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            roots = [base / side for side in ("old", "new")]
            for root in roots:
                (root / "zh").mkdir(parents=True)
                (root / "ok.ftl").write_text("ok = Good\n", encoding="utf-8")
            for side, root in zip(("old", "new"), roots):
                bad = root / "zh" / "panel.ftl"
                prefix = "\ufeff# 🚲\r\npanel = 傍".encode()
                for offset, invalid in [(len(prefix), b"\xff"), (len(prefix), b"\xe2\x82")]:
                    bad.write_bytes(prefix + invalid)
                    run = subprocess.run([sys.executable, "-ISB", str(ROOT / "ripples.py"),
                                          "compare", *roots], text=True, capture_output=True)
                    self.assertEqual(run.returncode, 2)
                    self.assertIn(f"{side} bundle zh/panel.ftl: invalid UTF-8 at byte {offset} (0-based)", run.stderr)
                bad.unlink()

    def test_valid_bom_unicode_and_mixed_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.ftl").write_bytes("\ufeff-t = A\r\n# note\rfield = 🚲{ -t }\r\n".encode())
            _, graph = ripples.load_bundle(root)
            self.assertEqual(graph["edges"][0]["site"], {"file": "a.ftl", "line": 3, "column": 12})


class AlternativesTests(unittest.TestCase):
    def test_real_fixture_offline_new_and_old_isolation(self):
        import shutil

        before = ROOT / "examples/firefox"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            after = base / "after"
            shutil.copytree(before, after)
            brand = after / "brand.ftl"
            brand.write_text(brand.read_text().replace("= Firefox", "= Review Build"))
            panel = after / "browser.ftl"
            # Remove just the branch that runs when popupCount is zero.
            panel.write_text(panel.read_text().replace("[0] { -brand-short-name } prevented", "[0] This browser prevented"))
            result = ripples.compare(before, after)
            report = base / "snapshot.json"
            ripples.save_report(report, result)
            shutil.rmtree(after)
            loaded = ripples.open_report(report)
            message = "redirect-warning-with-popup-message"
            for side, total in (("old", 3), ("new", 2)):
                output = ripples.display(loaded, source="-brand-short-name", message=message, side=side, paths=2)
                self.assertIn(f"{total} shortest site path(s) | showing 2", output)
                self.assertEqual(output.count("--["), 2)
                self.assertEqual("value/s1[0]" in output, side == "old")

    def test_cli_reopens_v1_package_and_validates_output_limit(self):
        cmd = [sys.executable, "-ISB", str(ROOT / "ripples.py"), "show", str(ROOT / "evidence/demo.json"),
               "--source=-product", "--message", "summary", "--side", "new", "--paths"]
        shown = subprocess.run(cmd + ["1"], text=True, capture_output=True, check=True)
        self.assertIn("1 shortest site path(s) | showing 1", shown.stdout)
        self.assertIn("value/s1[no] @ menu.ftl:4:22", shown.stdout)
        for invalid in ("0", "51", "many"):
            rejected = subprocess.run(cmd + [invalid], text=True, capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("--paths", rejected.stderr)

    def test_seed_zero_edges_ties_multiply_and_longer_paths_ignored(self):
        pairs = [("a", "-t"), ("a", "-t"), ("b", "a"), ("b", "a"), ("c", "-t"),
                 ("top", "b"), ("top", "c"), ("top", "c"), ("c", "top"), ("a", "a")]
        edges = [{"from": source, "to": target} for source, target in pairs]
        graph = {"edges": edges}
        _, choices, counts = ripples.shortest(graph, ripples.reverse_edges(graph), "-t", alternatives=True)
        self.assertEqual(counts, {"-t": 1, "a": 2, "b": 4, "c": 1, "top": 2})
        self.assertEqual(list(ripples.witnesses(edges, choices, "top", "-t")), [(6, 4), (7, 4)])
        self.assertEqual(list(ripples.witnesses(edges, choices, "-t", "-t")), [()])

    def test_deep_combinatorial_paths_are_bounded_and_lazy(self):
        edges = [{"from": str(i), "to": str(i - 1)} for i in range(1, 1501) for _ in range(2)]
        graph = {"edges": edges}
        _, choices, counts = ripples.shortest(graph, ripples.reverse_edges(graph), "0", alternatives=True)
        self.assertEqual(counts["59"], 2**59)
        self.assertEqual(counts["60"], ripples.COUNT_LIMIT + 1)
        self.assertEqual(len(next(ripples.witnesses(edges, choices, "1500", "0"))), 1500)

    def test_against_exhaustive_simple_path_oracle(self):
        rng = random.Random(48291)
        nodes = [str(i) for i in range(5)]
        for _ in range(60):
            edges = [{"from": rng.choice(nodes), "to": rng.choice(nodes)} for _ in range(12)]
            graph = {"edges": edges}
            tree, choices, counts = ripples.shortest(graph, ripples.reverse_edges(graph), "0", alternatives=True)
            for start in nodes:
                found = []
                todo = deque([(start, (), {start})])
                while todo:
                    field, path, seen = todo.popleft()
                    if field == "0":
                        found.append(path)
                        continue
                    for idx, edge in enumerate(edges):
                        if edge["from"] == field and edge["to"] not in seen:
                            todo.append((edge["to"], path + (idx,), seen | {edge["to"]}))
                if not found:
                    self.assertNotIn(start, tree)
                    continue
                expected = {p for p in found if len(p) == min(map(len, found))}
                actual = list(ripples.witnesses(edges, choices, start, "0"))
                self.assertEqual(len(actual), counts[start])
                self.assertEqual(set(actual), expected)
                self.assertEqual(tuple(ripples.primary_witness(graph, tree, start, "0")), actual[0])


if __name__ == "__main__":
    unittest.main()
