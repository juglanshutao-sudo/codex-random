import io
import subprocess
import sys
import unittest
import warnings
from zipfile import ZIP_STORED, ZipFile

from course_crate import inspect
from samples.make_demo import GRAPH, SAMPLES, pack


class CourseTest(unittest.TestCase):
    def modified(self, xml=GRAPH, entries=None):
        with io.BytesIO() as stream:
            with ZipFile(SAMPLES / "museum.zip") as z:
                archive = {n: z.read(n) for n in z.namelist()}
            archive["imsmanifest.xml"] = xml
            if entries:
                archive.update(entries)
            pack(stream, archive)
            stream.seek(0)
            return inspect(stream)

    def codes(self, report):
        return {d["code"] for d in report["diagnostics"]}

    def test_adapt(self):
        report = inspect(SAMPLES / "adapt-control.zip")
        act, = report["activities"]
        self.assertEqual((act["organization"], act["item"], act["kind"], act["launch"], act["status"]),
                         ("adapt_scorm", "item_1", "sco", "index_lms.html", "ready"))
        self.assertFalse(report["diagnostics"])

    def test_museum(self):
        r = inspect(SAMPLES / "museum.zip")
        self.assertFalse(r["diagnostics"])
        self.assertEqual([a["status"] for a in r["activities"]], ["container","ready","ready","ready","external"])
        a = r["activities"][1]
        self.assertEqual(a["trail"], ["hall","item-light"])
        self.assertEqual(a["closure"], ["light","common","credit"])
        self.assertEqual(r["resources"]["credit"]["referrers"], ["visitors/item-light","visitors/item-shadow","guides/repeat"])
        self.assertEqual(r["resources"]["light"]["launch"]["path"], "course/modules/light/光.html")
        self.assertIn("?mode=1#red", a["launch"])
        self.assertEqual(r["resources"]["credit"]["files"][0]["path"], "course/credits/作者.txt")

    def test_missing_shared(self):
        r = inspect(SAMPLES / "museum-missing.zip")
        self.assertEqual([a["item"] for a in r["activities"] if a["status"]=="blocked"], ["item-light","item-shadow","repeat"])
        self.assertIn("missing_file", self.codes(r))

    def test_moodle(self):
        for f,code in [("invalid","missing_manifest"),("badscorm","misplaced_manifest"),("validscorm","invalid_xml")]:
            with self.subTest(f=f):
                self.assertIn(code, self.codes(inspect(SAMPLES / f"moodle-{f}.zip")))

    def test_graph_errors(self):
        r = self.modified(GRAPH.replace('<file xml:base="credits/"', '<dependency identifierref="common"/><dependency identifierref="absent"/><file xml:base="credits/"'))
        self.assertTrue({"dependency_cycle","unknown_dependency"} <= self.codes(r))
        self.assertEqual(r["activities"][1]["status"],"blocked")

    def test_item_bad_ref(self):
        r=self.modified(GRAPH.replace('identifierref="light"', 'identifierref="nothere"'))
        self.assertIn("unknown_resource", self.codes(r))
        self.assertEqual(r["activities"][1]["status"],"blocked")

    def test_duplicate_ids(self):
        r=self.modified(GRAPH.replace('identifier="credit"', 'identifier="light"'))
        self.assertIn("duplicate_identifier",self.codes(r))
        self.assertFalse(r["activities"])

    def test_paths(self):
        for href, code in [("sub//start.html", "invalid_path"), ("../media/", "directory_target"),("START.HTML","missing_file"),
                           ("../../../../escape","invalid_path"),("/file","invalid_path"),("%2e%2e/%2e%2e/%2e%2e/%2e%2e/escape","invalid_path")]:
            with self.subTest(href=href):
                r=self.modified(GRAPH.replace('href="start.html"',f'href="{href}"',1))
                self.assertIn(code,self.codes(r))
                self.assertEqual(r["activities"][2]["status"],"blocked")

    def test_external_base(self):
        r=self.modified(GRAPH.replace('xml:base="shadow/"','xml:base="https://example.org/course/"'))
        self.assertEqual(r["activities"][2]["launch"],"https://example.org/course/start.html")
        self.assertEqual(r["activities"][2]["status"],"external")

    def test_ambiguous_archive(self):
        for second in ["imsmanifest.xml","./imsmanifest.xml","imsmanifest.xml/"]:
            with self.subTest(second=second), io.BytesIO() as b:
                with warnings.catch_warnings(), ZipFile(b,"w") as z:
                    warnings.simplefilter("ignore")
                    z.writestr("imsmanifest.xml",GRAPH)
                    z.writestr(second,"")
                b.seek(0)
                self.assertFalse(inspect(b)["activities"])
                b.seek(0)
                self.assertTrue(self.codes(inspect(b)) & {"ambiguous_member","invalid_member"})

    def test_unreadable_file(self):
        with io.BytesIO() as b:
            with ZipFile(b,"w",compression=ZIP_STORED) as z:
                z.writestr("imsmanifest.xml",(SAMPLES / "adapt-1.2-imsmanifest.xml").read_bytes())
                z.writestr("index_lms.html",b"unique payload")
            damaged=io.BytesIO(b.getvalue().replace(b"unique payload",b"broken payload"))
            r=inspect(damaged)
            self.assertIn("unreadable_file",self.codes(r))
            self.assertEqual(r["activities"][0]["status"],"blocked")

    def test_external_dependency(self):
        r = self.modified(GRAPH.replace('href="projection.txt"', 'href="https://example.org/projection.txt"'))
        self.assertEqual(r["activities"][1]["status"], "external_dependency")
        self.assertEqual(r["summary"]["errors"], 0)
        self.assertEqual(sum(d["code"] == "external_dependency" for d in r["diagnostics"]), 3)

    def test_item_parameters(self):
        r = self.modified(GRAPH.replace('identifier="item-light"', 'identifier="item-light" parameters="lang=zh"'))
        self.assertTrue(r["activities"][1]["launch"].endswith("?mode=1&amp;lang=zh#red".replace("&amp;","&")))

    def test_utf16_dtd(self):
        r = self.modified(('<!DOCTYPE manifest>' + GRAPH).encode('utf-16'))
        self.assertIn("unsupported_xml", self.codes(r))

    def test_namespace_isolation(self):
        r = self.modified(GRAPH.replace('<file href="光.html"/>', '<extra:file xmlns:extra="urn:meta" href="noise"/><file href="光.html"/>'))
        self.assertEqual(r["summary"]["errors"], 0)

    def test_cli(self):
        for name, expected in [("museum.zip",0),("museum-missing.zip",1),("missing-input.zip",2)]:
            p=subprocess.run([sys.executable,"course_crate.py",str(SAMPLES/name),"--format","json"],
                             cwd=SAMPLES.parent,capture_output=True,text=True)
            self.assertEqual(p.returncode,expected,p.stderr)
            self.assertIn('"diagnostics"',p.stdout)
        for fmt in ["text","csv"]:
            p=subprocess.run([sys.executable,"course_crate.py",str(SAMPLES/"museum.zip"),"--format",fmt],
                             cwd=SAMPLES.parent,capture_output=True,text=True,check=True)
            self.assertIn("item-light",p.stdout)

if __name__=="__main__":
    unittest.main()
