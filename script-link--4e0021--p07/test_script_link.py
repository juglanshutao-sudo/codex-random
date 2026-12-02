import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from script_link import NS, audit

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples" / "collection.xml"

def field(tag, *subs):
    f = ET.Element("datafield", tag=tag, ind1=" ", ind2=" ")
    for code, val in subs:
        ET.SubElement(f, "subfield", code=code).text = val
    return f

def record(*fields):
    r = ET.Element("record", xmlns=NS)
    r.extend(fields)
    return r

def run(*fields):
    return audit(io.BytesIO(ET.tostring(record(*fields))))["records"][0]

def cli(*args, data=None):
    return subprocess.run([sys.executable, str(ROOT/"script_link.py"), *args], input=data, capture_output=True)

class LinkTests(unittest.TestCase):
    def test_primary_orientation_depends_on_primary_script(self):
        multilingual = (
            field("880", ("6", "245-01/Latn"), ("a", "Or")),
            field("245", ("6", "880-01"), ("a", "אור")),
            field("880", ("6", "245-01/Arab/r"), ("a", "نور")),
        )
        r = run(*multilingual)
        self.assertEqual(r["diagnostics"], [])
        orientations = [f["links"][0]["orientation"] for f in r["fields"]]
        self.assertEqual(orientations, ["ltr", None, "rtl"])
        explicit = run(field("245", ("6", "880-01/Hebr/r")), field("880", ("6", "245-01/Latn")))
        self.assertEqual(explicit["fields"][0]["links"][0]["orientation"], "rtl")

    def test_group_text_follows_source_order(self):
        doc = record(field("880", ("6", "245-01/Latn"), ("a", "Or")),
                     field("245", ("6", "880-01"), ("a", "אור")),
                     field("880", ("6", "245-01/Arab/r"), ("a", "نور")))
        out = cli("-", data=ET.tostring(doc))
        self.assertEqual(out.returncode, 0)
        member_paths = [s.strip() for s in out.stdout.decode().splitlines() if s.startswith("      /")]
        self.assertEqual(member_paths, [f"/m:record/m:datafield[{i}]" for i in (1, 2, 3)])

    def test_collection_round_trip(self):
        report = json.loads(cli(str(SAMPLE), "--format", "json").stdout)
        self.assertEqual(report["summary"], dict(records=3, participating_fields=15, paired_groups=2,
                                                 intentional_00=2, diagnostics=6))
        a,b,c = report["records"]
        self.assertEqual([g["status"] for g in a["groups"]], ["paired"])
        group = a["groups"][0]
        self.assertEqual(group["alternates"], [f["path"] for f in a["fields"][1:3]])
        self.assertEqual([s["value"] for s in a["fields"][2]["subfields"] if s["code"]=="p"], ["風.", "雨."])
        self.assertEqual([f["status"] for f in a["fields"][3:]], ["intentional-00"]*2)
        self.assertEqual(b["fields"][0]["links"][0]["orientation"], "rtl")
        self.assertEqual(b["fields"][0]["subfields"][1]["value"], "باب القمر")
        self.assertEqual([g["status"] for g in c["groups"]],
                         ["tag-conflict", "ambiguous-base", "missing-alternate", "missing-base"])
        src = ET.parse(SAMPLE)
        for rec in report["records"]:
            for issue in rec["diagnostics"]:
                for path in [issue["path"], *issue["related_paths"]]:
                    rel = "." + path.removeprefix("/m:collection")
                    self.assertEqual(len(src.findall(rel, {"m":NS})), 1, path)
        self.assertEqual(c["diagnostics"][-1]["path"], c["path"]+"/m:datafield[7]/m:subfield[1]")

    def test_cross_tag_collision(self):
        result = run(field("100",("6","880-01")),field("245",("6","880-01")),
                     field("880",("6","245-01/$1")),field("880",("6","100-01/Cyrl")))
        self.assertEqual(result["groups"][0]["status"], "ambiguous-base")
        self.assertEqual(len(result["diagnostics"]), 2)

    def test_invalid_links_quarantine_occurrences(self):
        result = run(field("245",("6","880-01")),field("880",("6","245-01/Zzzz/r"),("6","245-02/$1")),
                     field("245",("6","880-02")),field("880",("6","245-02/Hant")))
        self.assertEqual([g["status"] for g in result["groups"]], ["invalid-member"]*2)
        self.assertIn(("repeated-link", "/m:record/m:datafield[2]/m:subfield[2]"),
                      [(i["code"],i["path"]) for i in result["diagnostics"]])

    def test_grammar_and_paths(self):
        for bad, code in [("245-01/(N/l","malformed-link"),("245-00/Ab","malformed-link"),
                          ("880-00","invalid-target"),("001-01","invalid-target"),
                          ("245-０１/$1","malformed-link"),("245-1","malformed-link")]:
            with self.subTest(bad=bad):
                r=run(field("880",("6",bad)))
                self.assertEqual(r["fields"][0]["status"], "invalid-link")
                self.assertEqual(r["diagnostics"][0]["code"], code)
                self.assertEqual(r["diagnostics"][0]["path"], "/m:record/m:datafield[1]/m:subfield[1]")
        r=run(field("880",("a","Titel"),("6","245-01/(B")),field("245",("6","880-01")))
        self.assertEqual(r["diagnostics"][0]["code"], "misplaced-link")
        self.assertEqual(r["diagnostics"][0]["path"], "/m:record/m:datafield[1]/m:subfield[2]")
        self.assertEqual(run(field("245",("6","880-00")))["diagnostics"][0]["code"],"base-zero")

    def test_presence_and_code_forms(self):
        for script in ("", "/(N", "/$1", "/Cyrl", "/220", "/(2/r"):
            with self.subTest(script=script):
                r=run(field("880",("6","100-44"+script)),field("100",("6","880-44")))
                self.assertEqual(r["diagnostics"],[])
                self.assertEqual(r["groups"][0]["regular"],["/m:record/m:datafield[2]"])
        r=run(field("880",("6","245-09/Hans")),field("245",("a","Bridge")))
        self.assertEqual(r["groups"][0]["status"],"missing-base")
        self.assertEqual(len(r["fields"]),1)
        self.assertEqual(run(field("245",("a","untagged")))["diagnostics"],[])

    def test_export_and_late_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"audit.json"
            result=cli(str(SAMPLE),"--format","json","--fail-on-findings","-o",str(dest))
            self.assertEqual(result.returncode,1)
            content=dest.read_bytes()
            self.assertEqual(json.loads(content)["summary"]["diagnostics"],6)
            self.assertEqual(cli(str(SAMPLE),"-o",str(dest)).returncode,2)
            self.assertEqual(dest.read_bytes(),content)
            fresh=Path(tmp)/"new"
            for bad in (SAMPLE.read_bytes()[:-12], b'<record/>',b'<record xmlns="http://www.loc.gov/MARC21/slim"><oops/></record>'):
                result=cli("-","-o",str(fresh),data=bad)
                self.assertEqual(result.returncode,2)
                self.assertFalse(fresh.exists())
                self.assertEqual(result.stdout,b'')
            self.assertEqual(list(Path(tmp).iterdir()),[dest])

    def test_record_identity_uses_document_order(self):
        c=ET.Element("collection",xmlns=NS)
        for f in (field("245",("6","880-22")), field("880",("6","245-22/$1"))):
            r=ET.SubElement(c,"record")
            ET.SubElement(r,"controlfield",tag="001").text="same"
            r.append(f)
        report=audit(io.BytesIO(ET.tostring(c)))
        self.assertEqual(report["summary"]["paired_groups"],0)
        self.assertEqual([r["groups"][0]["status"] for r in report["records"]],["missing-alternate","missing-base"])

    def test_late_failure_after_many_valid_records(self):
        prefix = f'<collection xmlns="{NS}">'.encode()
        valid = b'<record><controlfield tag="001">repeat</controlfield></record>'
        for tail in (b"<record>", b"<unexpected/></collection>", b"</collection><extra/>"):
            for fmt in ("text", "json"):
                inp = prefix + valid * 375 + tail
                with self.subTest(tail=tail, fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                    for args in ([], ["-o", str(Path(tmp)/"report")]):
                        response = cli("-", "--format", fmt, *args, data=inp)
                        self.assertEqual(response.returncode, 2)
                        self.assertEqual(response.stdout, b"")
                    self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_empty_and_singleton_stream_exports(self):
        empty = f'<m:collection xmlns:m="{NS}"/>'.encode()
        single = ET.tostring(record(field("880", ("6","245-00/Hans"), ("a","桥"))))
        for source in (empty, single, SAMPLE.read_bytes()):
            response = cli("-", "--format", "json", data=source)
            self.assertEqual(response.returncode, 0)
            materialized = audit(io.BytesIO(source))
            expected = (json.dumps(materialized, indent=2, ensure_ascii=False) + "\n").encode()
            self.assertEqual(response.stdout, expected)

    def test_stdin_readable_report(self):
        result=cli("-",data=SAMPLE.read_bytes())
        self.assertEqual(result.returncode,0)
        text=result.stdout.decode()
        self.assertIn("باب القمر",text)
        self.assertIn('$p "風." $p "雨."',text)
        self.assertIn("同一编号中的常规字段标签不一致",text)
        self.assertIn("intentional-00",text)

if __name__ == "__main__":
    unittest.main()
