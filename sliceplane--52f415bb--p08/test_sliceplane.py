import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from phantom import write_slice

HERE = Path(__file__).resolve().parent


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def invoke(self, *files, opts=(), expected=0):
        output = self.work / "report.json"
        command = [sys.executable, "-B", str(HERE / "sliceplane.py"), *map(str, files),
                   *opts, "-o", str(output)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertTrue(output.is_file(), "CLI must produce a readable JSON report")
        return json.loads(output.read_text())

    def test_sagittal_order_is_geometric(self):
        paths = list((HERE / "examples/regular").glob("*.dcm"))
        first = self.invoke(*paths)
        second = self.invoke(*reversed(paths))
        self.assertEqual(first, second)
        stack = first["stacks"][0]
        self.assertEqual([Path(p["members"][0]["file"]).name for p in stack["planes"]],
                         ["z.dcm", "a.dcm", "m.dcm"])
        self.assertEqual([s["gap_mm"] for s in stack["intervals"]], [2, 2])
        self.assertEqual(stack["status"], "regular")

    def test_coincident_files_and_shifted_gaps(self):
        report = self.invoke(HERE / "examples/shifted", opts=["--expected-mm", "2"], expected=1)
        stack = report["stacks"][0]
        self.assertEqual([len(p["members"]) for p in stack["planes"]], [1, 2, 1])
        self.assertEqual([v["gap_mm"] for v in stack["intervals"]], [2, 4])
        self.assertEqual([v["max_shift_mm"] for v in stack["intervals"]], [0.25, 0.5])
        self.assertIn("spacing_mismatch", stack["intervals"][1]["issues"])

    def test_separate_reference_frames(self):
        write_slice(self.work / "a.dcm", 1, (0, 0, 0))
        write_slice(self.work / "b.dcm", 2, (2, 0, 0), frame=2)
        stacks = self.invoke(self.work, expected=1)["stacks"]
        self.assertEqual(len(stacks), 2)
        self.assertTrue(all(x["status"] == "insufficient" for x in stacks))

    def test_nonparallel_or_in_plane_flip_refuses_common_stack(self):
        write_slice(self.work / "a", 1, (0, 0, 0))
        write_slice(self.work / "b", 2, (2, 0, 0), (0, -1, 0, 0, 0, -1))
        stack = self.invoke(self.work, expected=1)["stacks"][0]
        self.assertIn("mixed_orientation", stack["issues"])
        self.assertEqual(stack["intervals"], [])
        self.assertEqual(len(stack["files"]), 2)

    def test_rigid_rotation_translation_and_mixed_vr(self):
        n = (0.6, 0.8, 0)
        r = (-0.8, 0.6, 0)
        for i, t in enumerate([0, 2, 4]):
            pos = [23 + t*n[0] + t*r[0]/8, -17 + t*n[1] + t*r[1]/8, -4]
            write_slice(self.work / str(i), i + 30, pos, (*r, 0, 0, 1), implicit=i == 1)
        stack = self.invoke(self.work, expected=1)["stacks"][0]
        for step in stack["intervals"]:
            self.assertAlmostEqual(step["gap_mm"], 2)
            self.assertAlmostEqual(step["max_shift_mm"], 0.25)

    def test_zero_spacing_is_allowed_only_for_corresponding_singleton(self):
        from sliceplane import read_geometry
        for i,(rows,cols,spacing,valid) in enumerate([
            (1,2,[0,.7],True), (2,1,[.7,0],True), (1,1,[0,0],True),
            (1,2,[.7,0],False), (2,2,[0,.7],False), (1,2,[-.1,.7],False)]):
            file = self.work / str(i)
            write_slice(file,55+i,(0,0,i),Rows=rows,Columns=cols,PixelSpacing=spacing)
            if valid:
                self.assertEqual(read_geometry(file,str(file))[1]["pixel_spacing_mm"],spacing)
            else:
                with self.assertRaises(ValueError):
                    read_geometry(file,str(file))

    def test_affine_patient_frame_and_rejection(self):
        for k in range(3):
            write_slice(self.work / str(k),60+k,(2*k,5+.25*k,9),
                        PixelSpacing=[.8,.6])
        fit=self.invoke(self.work, expected=1)["stacks"][0]["affine_fit"]
        self.assertTrue(fit["available"])
        self.assertEqual(fit["column_row_slice_to_patient_mm"],
                         [[0,0,2,0],[.6,0,.25,5],[0,.8,0,9],[0,0,0,1]])
        write_slice(self.work / "1",61,(2,5.75,9),PixelSpacing=[.8,.6])
        bad=self.invoke(self.work,expected=1)["stacks"][0]["affine_fit"]
        self.assertFalse(bad["available"])
        self.assertNotIn("column_row_slice_to_patient_mm",bad)
        self.assertAlmostEqual(bad["max_corner_error_mm"],.5)

    def test_cumulative_subtolerance_shifts_raise_volume_issue(self):
        for k,shift in enumerate((0,.008,.016,.008,0)):
            write_slice(self.work / str(k),60+k,(32+2*k,shift,0))
        stack=self.invoke(self.work,expected=1)["stacks"][0]
        self.assertEqual(stack["status"],"review")
        self.assertIn("affine_corner_mismatch",stack["issues"])
        self.assertAlmostEqual(stack["affine_fit"]["max_corner_error_mm"],.016)

    def test_tolerance_chain_is_ambiguous(self):
        for i, x in enumerate([0, 0.009, 0.018, 2]):
            write_slice(self.work / str(i), i + 20, (x, 0, 0))
        stack = self.invoke(self.work, expected=1)["stacks"][0]
        self.assertIn("tolerance_chain", stack["planes"][0]["issues"])
        self.assertAlmostEqual(stack["planes"][0]["span_mm"], 0.018)

    def test_bad_files_do_not_suppress_valid_neighbors(self):
        write_slice(self.work / "no-orientation", 2, (2, 0, 0), ImageOrientationPatient=None)
        write_slice(self.work / "invalid-axes", 3, (4, 0, 0), (0, 1, 0, 0, 1, 0))
        write_slice(self.work / "many", 5, (1, 0, 0), NumberOfFrames="2")
        (self.work / "bad").write_bytes(b"not DICOM")
        report = self.invoke(self.work, HERE / "examples/regular", expected=1)
        self.assertEqual(len(report["rejected"]), 4)
        self.assertEqual(report["stacks"][0]["status"], "regular")
        self.assertEqual(self.invoke(self.work, HERE / "examples/regular", expected=1), report)

    def test_terminal_lists_the_actionable_review_reasons(self):
        out = self.work / "report.json"
        res = subprocess.run([sys.executable, "-B", str(HERE / "sliceplane.py"),
                              str(HERE / "examples/shifted"), "-o", str(out)],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 1)
        for issue in ("coincident_candidates", "in_plane_shift", "spacing_mismatch"):
            self.assertIn(issue, res.stdout)

    def test_shape_mismatch_and_repeated_uid_are_preserved(self):
        write_slice(self.work / "first", 9, (0, 0, 0))
        write_slice(self.work / "second", 9, (2, 0, 0), Columns=3)
        stack = self.invoke(self.work, expected=1)["stacks"][0]
        self.assertEqual(set(stack["issues"]), {"repeated_sop_uid", "grid_mismatch"})
        self.assertEqual(stack["source_count"], 2)

    def test_impossible_tolerance_fails_cleanly(self):
        out = self.work / "new.json"
        result = subprocess.run([sys.executable, "-B", str(HERE / "sliceplane.py"),
                                 str(HERE / "examples/regular"), "--mm", "nan", "-o", str(out)],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(out.exists())

    def test_existing_input_cannot_be_overwritten(self):
        item = self.work / "source.dcm"
        write_slice(item, 1, (0, 0, 0))
        before = item.read_bytes()
        result = subprocess.run([sys.executable, "-B", str(HERE / "sliceplane.py"),
                                 str(item), "-o", str(item)], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(item.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
