import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


class PaintingCompatibility(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((EX / "manifest.json").read_text())
        self.canvas = self.manifest["items"][0]
        self.annotations = self.canvas["items"][0]["items"]

    def convert(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            scratch = Path(temp)
            path = scratch / "manifest.json"
            path.write_text(json.dumps(self.manifest))
            out = scratch / "out"
            proc = subprocess.run(
                [sys.executable, "-B", ROOT / "register.py", path, EX / "registration.json", "--out", out],
                capture_output=True, text=True,
            )
            self.assertIn(proc.returncode, (0, 3), proc.stderr)
            report = json.loads((out / "report.json").read_text())
            files = list((out / "pages").glob("*.json"))
            if proc.returncode == 3:
                self.assertEqual(files, [])
                self.assertNotIn("annotations", json.loads((out / "manifest.json").read_text())["items"][0])
            return proc.returncode, report, [json.loads(f.read_text()) for f in files]

    def test_single_painting_scalar_or_list(self):
        expected = self.convert()
        self.assertEqual(expected[0], 0)
        for form in (["painting"], ["describing", "painting"], ["painting", "describing"]):
            with self.subTest(form=form):
                self.annotations[0]["motivation"] = form
                self.assertEqual(self.convert(), expected)

    def test_two_paintings_across_pages(self):
        second = copy.deepcopy(self.annotations[0])
        second["motivation"] = ["describing", "painting"]
        second["id"] += "-second"
        second["body"]["id"] += "-second"
        self.canvas["items"].append({"id": self.canvas["id"] + "/extra", "type": "AnnotationPage", "items": [second]})
        status, report, _ = self.convert()
        self.assertEqual(status, 3)
        self.assertEqual(report["totals"]["written"], 0)
        self.assertIn("one embedded painting", report["pages"][0]["reason"])

    def test_nonpainting_array_does_not_add_an_image(self):
        other = copy.deepcopy(self.annotations[0])
        other.update(id=other["id"] + "-note", motivation=["commenting", "describing"])
        self.annotations.append(other)
        self.assertEqual(self.convert()[0], 0)

    def test_malformed_motivation_is_pending(self):
        other = copy.deepcopy(self.annotations[0])
        other.update(id=other["id"] + "-bad", motivation=["painting", {"value": "commenting"}])
        self.annotations.append(other)
        status, report, _ = self.convert()
        self.assertEqual(status, 3)
        self.assertIn("motivation", report["pages"][0]["reason"])

    def test_structured_rectangle_variants_preserve_annotations(self):
        original = self.convert()
        cid = self.canvas["id"]
        value = self.annotations[0]["target"].split("#")[1]
        for source in (cid, {"type": "Canvas", "id": cid}):
            with self.subTest(source=source):
                self.annotations[0]["target"] = {
                    "type": "SpecificResource", "source": source, "selector": {
                        "type": "FragmentSelector", "value": value}}
                self.assertEqual(self.convert(), original)

    def test_structured_geometry_rejects_ambiguity_or_unknown_source(self):
        cid = self.canvas["id"]
        rect = {"type": "FragmentSelector", "value": "xywh=20,12,125,410"}
        target = {"type": "SpecificResource", "source": cid, "selector": rect}
        for replacement in (
            dict(target, source=cid + "-other"), dict(target, selector=[rect]),
            dict(target, selector=dict(rect, refinedBy={"type": "SvgSelector"})),
            dict(target, selector=dict(rect, conformsTo="https://example.org/geo")),
            dict(target, selector=dict(rect, value="xywh=percent:1,1,90,90")),
            dict(target, selector=dict(rect, value="xywh=20,12,126,410")),
            dict(target, state={"type": "TimeState"}), dict(target, selector=None),
        ):
            with self.subTest(target=replacement):
                self.annotations[0]["target"] = replacement
                self.assertEqual(self.convert()[0], 3)

    def test_whole_canvas_forms(self):
        import sys
        sys.path.insert(0, str(ROOT))
        from register import painting_rectangle
        cid = self.canvas["id"]
        expected = (0, 0, 170, 450)
        for target in (cid, {"id": cid, "type": "Canvas"}, {"type": "SpecificResource", "source": cid}):
            self.assertEqual(painting_rectangle(target, cid, (170,450)), expected)
