import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F

import cue
from timing import InputError, resolve

ROOT = Path(__file__).resolve().parent
def doc(body, params=""):
    return (f'<tt xmlns="http://www.w3.org/ns/ttml" xmlns:ttp="http://www.w3.org/ns/ttml#parameter" {params}>'
            f'<body>{body}</body></tt>').encode()

def result(body, params=""):
    return resolve(doc(body, params), "fixture.ttml")

def cli(*args):
    return subprocess.run([sys.executable, "-B", ROOT / "cue.py", *args], capture_output=True, text=True)

class Timeline(unittest.TestCase):
    def test_issue_3246_equivalence(self):
        wrapped = resolve((ROOT / "examples/issue-3246.ttml").read_bytes(), "issue")
        flat = result('<div><p begin="69.583s" end="71.125s">Lara.</p><p begin="87.208s" end="88.833s">Stil.</p></div>')
        self.assertEqual(cue.vtt(wrapped), cue.vtt(flat))
        self.assertEqual([(c["start_ms"], c["end_ms"]) for c in wrapped["cues"]], [(69583,71125),(87208,88833)])
        self.assertEqual(wrapped["nodes"][wrapped["cues"][0]["path"]]["end_source"], "/tt/body[1]/div[1]/div[1]")

    def test_sequence_uses_implicit_parallel_end(self):
        r = result('<div begin="2s" timeContainer="seq"><div><p dur="3s">A</p><p dur="1s">B</p></div>'
                   '<p begin="1s" end="4s" dur="9s">C</p></div>')
        node = r["nodes"][r["cues"][2]["path"]]
        self.assertEqual((node["anchor_s"],node["start_s"],node["end_s"]),("5","6","9"))
        self.assertTrue(node["anchor"].endswith("/div[1]/div[1]:end"))

    def test_clipping_and_hidden_rows(self):
        r = result('<div end="5s"><div begin="2s" end="8s"><p dur="6s">a</p><p begin="4s" dur="1s">b</p></div></div>')
        self.assertEqual([c["status"] for c in r["cues"]], ["exported","outside"])
        for c in r["cues"]:
            self.assertEqual(r["nodes"][c["path"]]["end_source"], "/tt/body[1]/div[1]")
        self.assertNotIn("C0002", cue.vtt(r))

    def test_tick_default(self):
        r = result('<div><p dur="2t">a</p></div>')
        self.assertEqual(r["cues"][0]["end_s"],"2")
        r = result('<div><p dur="1t">a</p></div>', 'ttp:frameRate="30" ttp:frameRateMultiplier="1000 1001" ttp:subFrameRate="2"')
        self.assertEqual(r["cues"][0]["end_s"],"1001/60000")

    def test_clock_frames(self):
        r = result('<div><p begin="01:02:03:29.1" dur="1f">a</p></div>', 'ttp:frameRate="30" ttp:subFrameRate="2"')
        self.assertEqual(F(r["cues"][0]["start_s"]), 3723 + F(59,60))

    def test_submillisecond_boundaries(self):
        r = result('<div timeContainer="seq"><p dur="0.5ms">x</p><p dur="0.4ms">y</p><p dur="1ms">z</p></div>')
        self.assertEqual([(c["start_ms"],c["end_ms"],c["status"]) for c in r["cues"]],
                         [(0,1,"exported"),(1,1,"below-ms"),(1,2,"exported")])

    def test_text_and_chronological_export(self):
        r = result('<div><p begin="2s" dur="1s">x &amp; &lt;<br/> y <span>Z</span></p><p dur="1s">A</p></div>')
        vtt = cue.vtt(r)
        self.assertLess(vtt.index("C0002"), vtt.index("C0001"))
        self.assertIn("x &amp; &lt;\ny Z", vtt)

    def test_bad_timing_and_nonmedia(self):
        bad = [('dur=".2s"', ''), ('dur="00:01:00:99"', ''), ('begin="2s" end="1s"', ''),
               ('dur="1s"', 'ttp:timeBase="smpte"'), ('dur="1s"', 'ttp:timeBase="clock"'),
               ('dur="1s"', 'ttp:tickRate="0"'), ('dur="1s"', 'ttp:frameRateMultiplier="1000 0"')]
        for attrs, params in bad:
            with self.subTest(attrs=attrs,params=params), self.assertRaises(InputError):
                result(f'<div><p {attrs}>A</p></div>', params)

    def test_rejected_input(self):
        invalid = [b"<tt", b"<!DOCTYPE tt><tt/>", b"<tt><body/></tt>", doc("<div><p>X</p></div>"),
                   doc('<div><p dur="1s"><span begin="0s">X</span></p></div>'), doc("").replace(b"</tt>", b"<body/></tt>"),
                   doc('<div><p dur="1s" timeContainer="seq">x</p></div>'), doc("<div>" * 65 + "</div>" * 65)]
        for sample in invalid:
            with self.subTest(sample=sample[:80]), self.assertRaises(InputError):
                resolve(sample, "bad")

    def test_reopen_and_atomic_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"deliver"
            self.assertEqual(cli("export",ROOT/"examples/studio.ttml",dest).returncode, 0)
            saved = (dest/"trace.json").read_bytes()
            self.assertIn("8001/500s → 18s", cli("inspect",dest,"C0004").stdout)
            self.assertEqual(cli("export",ROOT/"examples/issue-3246.ttml",dest).returncode, 2)
            self.assertEqual((dest/"trace.json").read_bytes(),saved)
            bad = Path(tmp)/"bad.ttml"
            bad.write_text("<tt>")
            self.assertEqual(cli("export",bad,Path(tmp)/"other").returncode, 2)
            self.assertFalse((Path(tmp)/"other").exists())
            self.assertEqual(cli("inspect",dest,"C9999").returncode, 2)

    def test_visibility_inline_and_styles(self):
        for attr, hidden, default in (("display", "none", "auto"), ("visibility", "hidden", "visible"),
                                      ("opacity", "0", "1")):
            for where in ("span", "style"):
                def sample(value):
                    ns = 'xmlns:tts="http://www.w3.org/ns/ttml#styling"'
                    if where == "span":
                        return doc(f'<div><p dur="1s">A<span tts:{attr}="{value}">B</span></p></div>', ns)
                    head = f'<head><styling><style xml:id="x" tts:{attr}="{value}"/></styling></head>'
                    return doc('<div><p dur="1s">A<span style="x">B</span></p></div>', ns).replace(b"<body>",head.encode() + b"<body>")
                with self.subTest(where=where, attr=attr):
                    with self.assertRaises(InputError) as error:
                        resolve(sample(hidden), "visibility.ttml")
                    self.assertIn(f"/{where}[1]", str(error.exception))
                    self.assertIn(f"tts:{attr}", str(error.exception))
                    self.assertEqual(resolve(sample(default), "visibility.ttml")["cues"][0]["text"], "AB")

    def test_branch_witnesses_and_equal_ends(self):
        report = result('<div timeContainer="seq"><div><p dur="2s">A</p><p begin="1s" dur="1s">B</p></div>'
                        '<p dur="1s">C</p></div>')
        group = "/tt/body[1]/div[1]/div[1]"
        children = [group + "/p[1]", group + "/p[2]"]
        self.assertEqual(report["nodes"][group]["end_children"], children)
        origin = report["nodes"][report["cues"][2]["path"]]["anchor"]
        self.assertEqual(origin, group + ":end")
        output = cue.explain(report, report["cues"][2])
        self.assertEqual(output.count("决定组终点的子项 · "), 2)
        # V1 bundles store parent pointers but lack explicit winner lists.
        for node in report["nodes"].values():
            del node["end_children"]
        self.assertEqual(cue.explain(report, report["cues"][2]), output)

    def test_empty_and_tied_explicit_end(self):
        report = result('<div timeContainer="seq"><div/><p dur="1s" end="1s">&lt;OK&gt;</p></div>')
        markup = cue.page(report)
        self.assertIn("空内容 · 结束于起点", markup)
        self.assertIn("本节点的 end / dur", markup)
        self.assertIn("媒体时间零点", markup)
        self.assertIn("&lt;OK&gt;", markup)
        self.assertNotIn("<OK>", markup)
        targets = re.findall(r' id="([^"]+)"', markup)
        jumps = re.findall(r' href="#([^"]+)"', markup)
        self.assertEqual(len(targets),len(set(targets)))
        self.assertLessEqual(set(jumps),set(targets))
        self.assertIn("文档没有包含文字的段落", cue.page(result("<div/>")))

    def test_demo_matches_saved_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "studio"
            self.assertEqual(cli("demo", bundle).returncode, 0)
            for part in ("trace.json", "subtitles.vtt", "index.html"):
                self.assertEqual((bundle / part).read_bytes(), (ROOT / "evidence/studio" / part).read_bytes())

    def test_broken_saved_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            r = result('<div><p dur="1s">x</p></div>')
            path = r["cues"][0]["path"]
            r["nodes"][path]["parent"] = path
            (dest/"trace.json").write_text(json.dumps(r))
            self.assertIn("循环", cli("inspect",dest,"C0001").stderr)


if __name__ == "__main__":
    unittest.main()
