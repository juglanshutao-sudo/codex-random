"""Black-box CLI checks; run from the project root."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "surface_span.py")]
EDGE = str(ROOT / "examples/edge-cases.conllu")
REAL = str(ROOT / "examples/french-gsd.conllu")


def row(key, form="a", misc="_"):
    return "\t".join([key, form, "_", "_", "_", "_", "_", "_", "_", misc])


def stdin(text, *args):
    return subprocess.run(CLI + ["-", "--format", "jsonl", *args], input=text.encode() if isinstance(text, str) else text, capture_output=True)


def node(text, *rows):
    return "\n".join(["# sent_id = id", "# text = " + text, *rows]) + "\n\n"


def files(path, *args):
    return subprocess.run(CLI + [path, "--format", "jsonl", *args], capture_output=True, encoding="utf-8")


class SurfaceSpanTests(unittest.TestCase):
    def test_real_contraction_and_slices(self):
        p = files(REAL, "--sent-id", "fr-ud-test_00002")
        self.assertEqual(p.returncode, 0)
        r = json.loads(p.stdout)
        self.assertEqual((r["text_line"], len(r["tokens"])), (2, 15))
        du = r["tokens"][11]
        self.assertEqual((du["id"], du["line"], du["char"], du["byte"]), ("12-13", 14, [63,65], [66,68]))
        self.assertEqual([m["form"] for m in du["members"]], ["de", "le"])
        for t in r["tokens"]:
            self.assertEqual(r["reference"][slice(*t["char"])], t["form"])
            self.assertEqual(r["reference"].encode()[slice(*t["byte"])].decode(), t["form"])

    def test_empty_combining_and_final_space(self):
        r = json.loads(files(EDGE, "--sent-id", "lab-combining").stdout)
        self.assertEqual([n["id"] for n in r["empty_nodes"]], ["0.1", "1.1"])
        self.assertEqual([t["byte"] for t in r["tokens"]], [[0,2],[3,9],[9,12]])
        self.assertEqual([t["char"] for t in r["tokens"]], [[0,2],[3,8],[8,9]])
        self.assertEqual(r["tokens"][-1]["after"], "")

    def test_spacing_on_range_prevails(self):
        r = json.loads(stdin(node("aux!", row("1-2","aux","SpaceAfter=No"), row("1","à"),row("2","les"), row("3","!"))).stdout)
        self.assertEqual(r["status"], "match")

    def test_mismatch_localized_and_no_normalization(self):
        p = files(EDGE, "--sent-id", "lab-space")
        self.assertEqual(p.returncode, 1)
        diff = json.loads(p.stdout)["first_difference"]
        self.assertEqual((diff["char"], diff["byte"], diff["location"], diff["reference"]), (1,3,"separator_after","。"))
        d = json.loads(stdin(node("é",row("1","e\u0301"))).stdout)["first_difference"]
        self.assertEqual((d["char"],d["reference"],d["reconstructed"]), (0,"é","e"))

    def test_missing_separator_and_actual_form_change(self):
        sample = ROOT / "examples/missing-gap.conllu"
        p = files(str(sample))
        self.assertEqual(p.returncode, 1)
        d = json.loads(p.stdout)["first_difference"]
        self.assertEqual((d["char"], d["byte"], d["line"], d["token_id"], d["location"]),
                         (1, 3, 3, "1", "missing_separator_after"))
        self.assertEqual(d["source_column"], "MISC")
        raw = node("甲丙", row("1", "甲", "SpaceAfter=No"), row("2", "乙"))
        d = json.loads(stdin(raw).stdout)["first_difference"]
        self.assertEqual((d["line"], d["location"], d["source_column"]), (4, "form", "FORM"))

    def test_prefix_eof_on_either_side(self):
        for ref, form, expected in [("é","éa",(None,"a")),("éa","é",("a",None))]:
            d = json.loads(stdin(node(ref,row("1",form))).stdout)["first_difference"]
            self.assertEqual((d["reference"],d["reconstructed"]), expected)
            self.assertEqual((d["char"],d["byte"]), (1,2))

    def test_invalid_ranges_and_gaps(self):
        for ids, line in [(["1-2","1","2-3","2","3"],5),(["1-3","1","2"],3),(["2-4","1","2"],3),
                          (["1-1","1"],3),(["2"],3),(["1","1.2"],4),(["1-2","0.1","1","2"],4)]:
            with self.subTest(ids=ids):
                p = stdin(node("",*(row(i) for i in ids)))
                self.assertEqual(p.returncode, 2)
                self.assertEqual(json.loads(p.stdout)["error"]["line"], line)

    def test_empty_tenth_and_mwt_internal(self):
        seq = [row("1-2"),row("1")] + [row(f"1.{i}") for i in range(1,11)] + [row("2")]
        r = json.loads(stdin(node("a",*seq)).stdout)
        self.assertEqual(len(r["empty_nodes"]),10)
        self.assertEqual(len(r["tokens"]),1)

    def test_missing_id_query_duplicate_and_missing_reference(self):
        self.assertEqual(files(REAL, "--sent-id","absent").returncode, 2)
        s = node("a", row("1"))
        p = stdin(s+s)
        self.assertEqual(p.returncode,2)
        self.assertIn("duplicate", json.loads(p.stdout.splitlines()[1])["error"]["reason"])
        p = stdin("# sent_id = lost\n"+row("1"))
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout)["status"],"unverified")

    def test_malformed_column_empty_input_and_bad_utf8(self):
        for s in ["1\ta\n", "  ", "", node("",row("01")), "# text = a\n# text = b\n"+row("1")]:
            self.assertEqual(stdin(s).returncode,2)
        p = stdin(b"# sent_id = foo\n\xff")
        self.assertEqual(p.returncode,2)
        self.assertIn(b"line 2",p.stderr)

    def test_extensions_reported_crlf_accepted(self):
        s = node("a",row("1","a",r"SpacesAfter=\n")).replace("\n","\r\n")
        r = json.loads(stdin(s).stdout)
        self.assertEqual(r["notices"][0]["attribute"],r"SpacesAfter=\n")
        self.assertEqual(r["status"],"match")

    def test_annotated_all_escapes_and_source_slices(self):
        # FORM is the normalized spelling. Its annotated spelling contains a tab and pipe.
        text = node("xy 🌊", row("1","xy",r"SpacesBefore=\s\t|SpacesInToken=x\t\py|SpacesAfter=\r\n"),
                    row("2","🌊",r"SpacesAfter=\\"))
        p = stdin(text, "--annotated")
        self.assertEqual(p.returncode, 0)
        record = json.loads(p.stdout)
        fragment = record["annotated_fragment"]
        self.assertEqual(record["text"], "xy 🌊")
        self.assertEqual(fragment["text"], " \tx\t|y\r\n🌊\\")
        spans = fragment["segments"]
        expected_parts = [" \t", "x\t|y", "\r\n", "🌊", "\\"]
        for s, expected in zip(spans, expected_parts, strict=True):
            self.assertEqual(fragment["text"][slice(*s["char"])],expected)
            self.assertEqual(fragment["text"].encode()[slice(*s["byte"])],expected.encode())
        self.assertEqual([s["line"] for s in spans], [3,3,3,4,4])
        self.assertEqual(spans[1]["encoded"], r"x\t\py")
        self.assertEqual((spans[3]["char"], spans[3]["byte"]), ([8,9],[8,12]))
        raw = stdin(text,"--format","fragment","--sent-id","id")
        self.assertEqual((raw.stdout, raw.returncode), (fragment["text"].encode(),0))

    def test_invalid_annotated_attributes_only_affect_explicit_mode(self):
        for bad in [r"SpacesAfter=\q", "SpacesAfter=" + "\\", "SpacesAfter", r"SpacesAfter=\t|SpacesAfter=\t",
                    r"SpaceAfter=No|SpacesAfter=\s"]:
            with self.subTest(bad=bad):
                s = node("x",row("1","x",bad))
                self.assertEqual(stdin(s).returncode,0)
                p = stdin(s,"--annotated")
                self.assertEqual(p.returncode,2)
                self.assertEqual(json.loads(p.stdout)["error"]["line"],3)
        p = stdin(node("a a",row("1"),row("2",misc=r"SpacesBefore=\t")),"--annotated")
        self.assertEqual(json.loads(p.stdout)["error"]["line"],4)

    def test_annotated_surface_owns_boundaries_and_member_attributes(self):
        text = node("aux!", row("1-2","aux",r"SpaceAfter=No|SpacesBefore=\n"),
                    row("1","à",r"SpacesAfter=\q"),row("2","les"),row("3","!"))
        fragment = json.loads(stdin(text,"--annotated").stdout)["annotated_fragment"]
        self.assertEqual(fragment["text"],"\naux!")
        self.assertEqual([s["id"] for s in fragment["segments"]], ["1-2"]*3+["3"]*2)
        self.assertEqual(fragment["segments"][2]["source"],"MISC.SpaceAfter=No")

    def test_byte_export_waits_for_unique_sentence(self):
        s = node("甲",row("1","甲",r"SpacesAfter=\s\n"))
        for text, sid in [(s+s,"id"),(s,"absent"),(node("a",row("1",misc=r"SpacesAfter=\x")),"id")]:
            p = stdin(text,"--format","fragment","--sent-id",sid)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
        p = stdin(s,"--format","fragment","--sent-id","id")
        self.assertEqual(p.stdout,"甲 \n".encode())
        self.assertEqual(stdin(s,"--format","fragment").returncode,2)

    def test_bhojpuri_release_sample(self):
        f = str(ROOT/"examples/bhojpuri.conllu")
        record = json.loads(files(f,"--annotated").stdout)
        fragment = record["annotated_fragment"]
        trace = next(s for s in fragment["segments"] if s.get("encoded"))
        self.assertEqual((trace["line"],trace["char"],trace["byte"],trace["encoded"]),
                         (9,[33,34],[89,90],r"\n"))
        self.assertEqual(fragment["text"].replace("\n"," "), record["reference"])
        p = subprocess.run(CLI+[f,"--format","fragment","--sent-id","f1-46"],capture_output=True)
        self.assertEqual(p.stdout,(ROOT/"evidence/bhojpuri-fragment.txt").read_bytes())

    def test_end_to_end_batch_failure_continues(self):
        p = files(EDGE)
        self.assertEqual(p.returncode,2)
        self.assertEqual([json.loads(l)["status"] for l in p.stdout.splitlines()], ["match","mismatch","invalid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
