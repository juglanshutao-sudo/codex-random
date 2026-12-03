import contextlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from copy import deepcopy
from pathlib import Path

from score_awake import ScoreError, compile_route, main, read_score, xml

EX = Path(__file__).parent / "examples"
START = '<barline location="left"><repeat direction="forward"/></barline>'
BACK = '<barline location="right"><repeat direction="backward"/></barline>'


def song(content):
    return xml(('<score-partwise><part id="P1">' + ''.join(
        f'<measure number="{i}">{x}</measure>' for i, x in enumerate(content, 1)
    ) + '</part></score-partwise>').encode())


def ids(root):
    return [row["source"] for row in compile_route(root)["route"]]


class Navigation(unittest.TestCase):
    def fail_at(self, root, code, measure):
        with self.assertRaises(ScoreError) as e:
            compile_route(root)
        self.assertEqual((e.exception.detail["error"], e.exception.detail.get("source")), (code, measure))

    def test_volta(self):
        self.assertEqual(ids(read_score(EX/"two-endings.musicxml")), [1,2,3,1,2,4])

    def test_coda_and_package(self):
        for path in ("ds-coda.musicxml","ds-coda.mxl"):
            out = compile_route(read_score(EX/path))
            self.assertEqual([r["source"] for r in out["route"]], [1,2,3,4,2,3,5])
            self.assertEqual(out["measures"][1]["steps"], [2,5])
            self.assertIn("D.S.", out["route"][4]["arrival"])

    def test_all_indices_round_trip(self):
        for file in ("ds-coda.mxl","two-endings.musicxml"):
            result = compile_route(read_score(EX/file))
            for src in result["measures"]:
                for occurrence, step in enumerate(src["steps"],1):
                    r = result["route"][step-1]
                    self.assertEqual((r["source"], r["occurrence"]), (src["source"],occurrence))

    def test_implicit_start(self):
        self.assertEqual(ids(song(["", BACK, ""])), [1,2,1,2,3])

    def test_nested_repeat(self):
        self.assertEqual(ids(song([START,START,BACK,BACK])),[1,2,3,2,3,4,1,2,3,2,3,4])

    def test_one_measure_repeat_and_external_map(self):
        triple = BACK.replace('direction="backward"', 'direction="backward" times="3"')
        self.assertEqual(ids(song(["",START+triple,"",START+BACK,""])),[1,2,2,2,3,4,4,5])

    def test_numbered_ending_multiple_times(self):
        r = read_score(EX/"two-endings.musicxml")
        for e in r.findall(".//ending"):
            e.set("number","1,2" if e.get("number")=="1" else "3")
        self.assertEqual(ids(r), [1,2,3,1,2,3,1,2,4])

    def test_equal_printed_numbers(self):
        r = song(["", BACK, ""])
        for m in r.findall("part/measure"): m.set("number","3a")
        out = compile_route(r)
        self.assertEqual([m["steps"] for m in out["measures"]],[[1,3],[2,4],[5]])

    def test_dc_fine(self):
        r = song(["",'<sound fine="yes"/>','<sound dacapo="yes"/>',""])
        out = compile_route(r)
        self.assertEqual([r["source"] for r in out["route"]],[1,2,3,1,2])
        self.assertEqual(out["end"],"Fine")
        self.assertEqual(out["measures"][-1]["steps"], [])

    def test_repeats_after_jump(self):
        for flag, expected in [("no",[1,2,1,2,3,1,2,3]), ("yes",[1,2,1,2,3,1,2,1,2,3])]:
            back = BACK.replace('direction="backward"', f'direction="backward" after-jump="{flag}"')
            self.assertEqual(ids(song([START,back,'<sound dacapo="yes"/>'])),expected)

    def test_volta_after_jump(self):
        r = read_score(EX/"two-endings.musicxml")
        ET.SubElement(ET.SubElement(r.find("part"),"measure",number="5"),"sound",dacapo="yes")
        self.assertEqual(ids(r),[1,2,3,1,2,4,5,1,2,4,5])

    def test_multiple_parts(self):
        r = read_score(EX/"ds-coda.musicxml")
        p = deepcopy(r.find("part")); p.set("id","P2"); r.append(p)
        self.assertEqual(ids(r),[1,2,3,4,2,3,5])
        p.find(".//sound[@dalsegno]").set("dalsegno","B")
        self.fail_at(r,"part-conflict",4)

    def test_missing_and_ambiguous_destinations(self):
        self.fail_at(read_score(EX/"missing-segno.musicxml"),"missing-target",4)
        self.fail_at(song(['<sound segno="S"/>','<sound segno="S"/>','<sound dalsegno="S"/>']),"duplicate-marker",2)

    def test_self_jump(self):
        self.fail_at(song(['<sound dalsegno="S" segno="S"/>']),"self-jump",1)

    def test_competing_exits(self):
        self.fail_at(song(['<sound dalsegno="S" tocoda="C"/>']),"competing-exits",1)

    def test_visual_only_and_unclosed(self):
        self.fail_at(song(['<direction><direction-type><words>D.S. al Coda</words></direction-type></direction>']),"visual-only",1)
        self.fail_at(song([START,""]),"unclosed",1)

    def test_interior_navigation(self):
        note = '<note><rest/><duration>1</duration></note>'
        self.fail_at(song([note+'<sound dacapo="yes"/>'+note]),"partial-measure",1)

    def test_time_only(self):
        self.fail_at(song(['<sound dacapo="yes" time-only="3"/>']),"time-only",1)

    def test_unknown_direction_and_resource_bound(self):
        self.fail_at(song(['<barline location="middle"><repeat direction="forward"/></barline>']),"bar-location",1)
        with self.assertRaises(ScoreError) as e:
            compile_route(song([START,BACK]),limit=3)
        self.assertEqual(e.exception.detail["error"],"step-limit")

    def test_cli_success_and_failure(self):
        for args, key, value in [(["--step","5"],"source",2),(["--source","3"],"steps",[3,6])]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(EX/"ds-coda.mxl"), "--json", *args]),0)
            self.assertEqual(json.loads(out.getvalue())[key],value)
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main([str(EX/"missing-segno.musicxml")]),2)
        self.assertEqual(out.getvalue(),"")
        self.assertEqual(json.loads(err.getvalue())["source"],4)

    def test_invalid_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"bad.mxl"
            with zipfile.ZipFile(file,"w") as z:
                z.writestr("META-INF/container.xml","<container/>")
            with self.assertRaises(ScoreError) as e:
                read_score(file)
            self.assertEqual(e.exception.detail["error"],"package-root")


if __name__ == "__main__":
    unittest.main()
