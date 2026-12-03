import io
import csv
import json
import subprocess
import sys
import unittest
import warnings
from xml.sax.saxutils import quoteattr
from zipfile import ZIP_STORED, ZipFile

from course_crate import inspect, resolve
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

    def test_missing_shared_evidence(self):
        report = inspect(SAMPLES / "museum-missing.zip")
        blocked = [a for a in report["activities"] if a["status"] == "blocked"]
        for activity in blocked:
            witness = activity["blocked_by"]
            self.assertEqual(witness["resource_path"], [activity["resource"], "common", "credit"])
            d = report["diagnostics"][witness["diagnostic_index"]]
            self.assertEqual((d["code"], d["where"]), ("missing_file", "credit/file[1]"))
        self.assertFalse(any(a.get("blocked_by") for a in report["activities"] if a["status"] != "blocked"))

    def test_shortest_shared_error(self):
        from evidence.v3_probe import branching
        report = inspect(branching())
        for activity in report["activities"]:
            self.assertEqual(activity["closure"], ["A", "B", "C", "M"])
            self.assertEqual(activity["blocked_by"]["resource_path"], ["A", "M"])

    def test_paths_against_exhaustive_dag_oracle(self):
        from itertools import combinations
        nodes = "ABCD"
        possible_edges = list(combinations(nodes, 2))
        items = "".join(f'<item identifier="item{n}" identifierref="{n}"/>' for n in nodes)
        for mask in range(1 << len(possible_edges)):
            edges = {edge for bit, edge in enumerate(possible_edges) if mask & (1 << bit)}
            entries = []
            for node in nodes:
                deps = "".join(f'<dependency identifierref="{dst}"/>' for src, dst in sorted(edges) if src == node)
                missing = '<file href="absent"/>' if node in "CD" else ""
                entries.append(f'<resource identifier="{node}" href="start">{deps}{missing}</resource>')
            manifest = (f'<manifest identifier="m"><organizations default="o"><organization identifier="o">'
                        f'{items}</organization></organizations><resources>{"".join(entries)}</resources></manifest>')
            report = self.modified(manifest, {"start": "ready"})
            for activity in report["activities"]:
                start = activity["resource"]
                # Enumerate every increasing path to a known bad declaration independently of the inspector.
                all_paths = [(start,)]
                for node in nodes:
                    prefixes = [path for path in all_paths if path[-1] == node]
                    for src, dst in edges:
                        if src == node:
                            all_paths.extend((*prefix, dst) for prefix in prefixes)
                paths = [path for path in all_paths if path[-1] in "CD"]
                with self.subTest(edges=edges, start=start):
                    if not paths:
                        self.assertEqual(activity["status"], "ready")
                        continue
                    witness = activity["blocked_by"]
                    path = tuple(witness["resource_path"])
                    self.assertIn(path, paths)
                    self.assertEqual(len(path), min(map(len, paths)))
                    diagnostic = report["diagnostics"][witness["diagnostic_index"]]
                    self.assertEqual((diagnostic["code"], diagnostic["where"]), ("missing_file", path[-1] + "/file[1]"))

    def test_direct_item_witnesses(self):
        xml = GRAPH.replace('identifierref="light"', 'identifierref="nowhere"')
        xml = xml.replace('xml:base="shadow/" href="start.html"', 'xml:base="shadow/"')
        report = self.modified(xml)
        for index, path, code in [(1, [], "unknown_resource"), (2, ["shadow"], "missing_launch")]:
            witness = report["activities"][index]["blocked_by"]
            self.assertEqual(witness["resource_path"], path)
            self.assertEqual(report["diagnostics"][witness["diagnostic_index"]]["code"], code)

    def test_cycle_witness(self):
        xml = GRAPH.replace('<file xml:base="credits/"', '<dependency identifierref="common"/><file xml:base="credits/"')
        report = self.modified(xml)
        for activity in report["activities"]:
            if activity["status"] != "blocked":
                continue
            witness = activity["blocked_by"]
            self.assertEqual(witness["resource_path"], [activity["resource"], "common", "credit"])
            self.assertEqual(report["diagnostics"][witness["diagnostic_index"]]["code"], "dependency_cycle")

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
        self.assertTrue(r["activities"][1]["launch"].endswith("?mode=1#red&lang=zh"))

    def test_activity_launch_suffixes(self):
        base = "course/modules/light/%E5%85%89.html"
        original = "%E5%85%89.html?mode=1#red"
        cases = [
            ("?mode=1#red", "#overview", "?mode=1#red"),
            ("", "#scene", "#scene"),
            ("?mode=1", "#scene", "?mode=1#scene"),
            ("#red", "?lang=en", "#red?lang=en"),
            ("?mode=1#red", "?lang=en#new", "?mode=1#red&lang=en#new"),
            ("?mode=1", "lang=en#new", "?mode=1&lang=en#new"),
            ("", "topic=a%23b&topic=a%26b#x%3Fy", "?topic=a%23b&topic=a%26b#x%3Fy"),
            ("?mode=1#red", "?&&", "?mode=1#red"),
            ("", "?&#scene", "#scene"),
            ("?document=%23chapter", "#scene", "?document=%23chapter#scene"),
            ("#", "#overview", "#"),
            ("?", "#it", "?#it"),
            ("?#", "lang=en", "?#&lang=en"),
            ("#what?now", "a=1", "#what?now&a=1"),
            ("?mode=1", "?lang=en", "?mode=1&lang=en"),
            ("#", "?lang=en#it", "#?lang=en#it"),
        ]
        for suffix, params, expected in cases:
            with self.subTest(suffix=suffix, parameters=params):
                xml = GRAPH.replace('href="' + original + '"', 'href=' + quoteattr("%E5%85%89.html" + suffix))
                xml = xml.replace('identifier="item-light"',
                                  'identifier="item-light" parameters=' + quoteattr(params))
                report = self.modified(xml)
                activity = report["activities"][1]
                self.assertEqual((activity["launch"], activity["status"]), (base + expected, "ready"))
                self.assertEqual(report["activities"][3]["launch"], base + suffix)
                self.assertEqual(report["resources"]["light"]["launch"]["path"], "course/modules/light/光.html")
                self.assertEqual(report["diagnostics"], [])

    def test_version_specific_item_parameters(self):
        item = 'identifier="item-light"'
        xml = GRAPH.replace(item, item + ' parameters="?lang=en#it"')
        for version in ["2004 4th Edition", "2004 3rd Edition", "CAM 1.3", "1.2"]:
            with self.subTest(version=version):
                report = self.modified(xml.replace("2004 4th Edition", version))
                route = report["activities"][1]
                expected = "?mode=1&lang=en#red" if version == "1.2" else "?mode=1#red&lang=en#it"
                self.assertTrue(route["launch"].endswith(expected))
                self.assertEqual(route["parameters"], "?lang=en#it")
        # A 2004 ADL resource identifies the edition family if metadata is absent.
        inferred = self.modified(xml.replace("<schemaversion>2004 4th Edition</schemaversion>", ""))
        self.assertTrue(inferred["activities"][1]["launch"].endswith("?mode=1#red&lang=en#it"))
        # Validate the legacy policy using the actual SCORM 1.2 template and namespace.
        adapt = (SAMPLES / "adapt-1.2-imsmanifest.xml").read_text()
        adapt = adapt.replace('identifier="item_1"', 'identifier="item_1" parameters="?lang=en"')
        adapt = adapt.replace('href="index_lms.html"', 'href="index_lms.html?q=1#red"', 1)
        report = self.modified(adapt, {"index_lms.html": "ready"})
        self.assertEqual(report["activities"][0]["launch"], "index_lms.html?q=1&lang=en#red")

    def test_query_presence_during_base_resolution(self):
        for prefix in ("", "https://example.org/"):
            for base, href, result in [
                    ("page?old#f", "?", "page?"), ("page?", "#s", "page?#s"),
                    ("page?a=1#f", "#", "page?a=1#"), ("page?old", "next", "next"),
                    ("page?old", "next?#f", "next?#f"), ("page?old", "next?x=%23#%3F", "next?x=%23#%3F")]:
                with self.subTest(prefix=prefix, base=base, href=href):
                    self.assertEqual(resolve(prefix + base, href), prefix + result)
        xml = GRAPH.replace('xml:base="light/" href="%E5%85%89.html?mode=1#red"',
                            'xml:base="light/%E5%85%89.html?" href="#red"')
        report = self.modified(xml.replace('identifier="item-light"', 'identifier="item-light" parameters="x=1"'))
        self.assertEqual(report["activities"][1]["launch"], "course/modules/light/%E5%85%89.html?#red&x=1")

    def test_external_activity_fragment(self):
        xml = GRAPH.replace('identifier="remote"', 'identifier="remote" parameters="#gallery"')
        xml = xml.replace('href="https://example.org/museum"', 'href="https://example.org/museum?lang=en"')
        report = self.modified(xml)
        remote = report["activities"][-1]
        self.assertEqual((remote["launch"], remote["status"]), ("https://example.org/museum?lang=en#gallery", "external"))

    def test_utf16_dtd(self):
        r = self.modified(('<!DOCTYPE manifest>' + GRAPH).encode('utf-16'))
        self.assertIn("unsupported_xml", self.codes(r))

    def test_namespace_isolation(self):
        r = self.modified(GRAPH.replace('<file href="光.html"/>', '<extra:file xmlns:extra="urn:meta" href="noise"/><file href="光.html"/>'))
        self.assertEqual(r["summary"]["errors"], 0)

    def test_cli_blocked_witness(self):
        path = str(SAMPLES / "museum-missing.zip")
        text = subprocess.run([sys.executable, "course_crate.py", path], cwd=SAMPLES.parent,
                              capture_output=True, text=True)
        self.assertEqual(text.returncode, 1)
        self.assertIn("light -> common -> credit", text.stdout)
        rows = subprocess.run([sys.executable, "course_crate.py", path, "--format", "csv"],
                              cwd=SAMPLES.parent, capture_output=True, text=True)
        self.assertEqual(rows.returncode, 1)
        activity = list(csv.DictReader(io.StringIO(rows.stdout)))[1]
        reason = json.loads(activity["blocked_by_json"])
        self.assertEqual(reason["resource_path"], ["light", "common", "credit"])
        self.assertEqual(reason["code"], "missing_file")
        self.assertIn("作者.txt", reason["message"])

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
