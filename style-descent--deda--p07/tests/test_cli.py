from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from make_examples import package

BEFORE = ROOT / "examples/field-before.odt"
AFTER = ROOT / "examples/field-after.odt"
INDENT = "style:paragraph-properties/fo:margin-left"


def run(*args, code=0, structured=True):
    args = [sys.executable, "-B", ROOT / "style_descent.py", *args]
    if structured:
        args.append("--json")
    proc = subprocess.run(args, text=True, capture_output=True)
    if proc.returncode != code:
        raise AssertionError((args, proc.returncode, proc.stdout, proc.stderr))
    if code == 2:
        assert "Traceback" not in proc.stderr
        return proc.stderr
    return json.loads(proc.stdout) if structured else proc.stdout


class Reader(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = Path(self.temp.name) / "modified.odt"
        with ZipFile(BEFORE) as archive:
            self.styles = archive.read("styles.xml").decode()
            self.content = archive.read("content.xml").decode()

    def save(self):
        package(self.file, self.styles, self.content)
        return self.file

    def test_full_trace(self):
        info = run("inspect", BEFORE, "2")
        self.assertEqual([r["kind"] for r in info["chain"]], ["default", "named", "named", "automatic"])
        self.assertEqual([r["value"] for r in info["properties"][INDENT]], ["0cm", "0.3cm", "0.8cm", "0.8cm"])
        self.assertEqual(info["paragraph"]["id"], "field-note")
        self.assertEqual(info["issues"], [])

    def test_list_default_heading_and_space(self):
        items = run("list", BEFORE)
        self.assertEqual([p["element"] for p in items], ["text:h"] + ["text:p"] * 3)
        self.assertIn("刻度线 在", items[1]["text"])
        self.assertEqual(run("inspect", BEFORE, "4")["properties"][INDENT][-1]["kind"], "default")

    def test_diff_and_export(self):
        d = run("diff", BEFORE, AFTER, "2")
        self.assertEqual({k: v["change"] for k, v in d["changes"].items()},
                         {INDENT: "source", "style:text-properties/fo:color": "value"})
        self.assertEqual(run("diff", BEFORE, BEFORE, "2")["changes"], {})
        report = Path(self.temp.name) / "report.json"
        with report.open("w") as stream:
            subprocess.run([sys.executable, ROOT / "style_descent.py", "diff", BEFORE, AFTER, "2", "--json"],
                           check=True, stdout=stream)
        self.assertEqual(json.loads(report.read_text()), d)

    def test_reordered_and_shadowed(self):
        self.styles = self.styles.replace('fo:margin-left="0.3cm"', 'fo:margin-left="0.4cm"')
        self.content = self.content.replace("<text:h ", "<text:p>Inserted</text:p><text:h ")
        d = run("diff", BEFORE, self.save(), "2", "--after-number", "3")
        self.assertEqual(d["before"]["id"], d["after"]["id"])
        self.assertEqual(d["changes"][INDENT]["change"], "overridden")

    def test_add_remove(self):
        self.styles = self.styles.replace('fo:margin-top="0.2cm"', 'fo:text-indent="0.2cm"')
        d = run("diff", BEFORE, self.save(), "2")
        self.assertEqual({v["change"] for v in d["changes"].values()}, {"added", "removed"})

    def test_cycle_and_missing_parent(self):
        self.styles = self.styles.replace('style:name="Body"', 'style:name="Body" style:parent-style-name="Field"')
        r = run("inspect", self.save(), "2", code=1)
        self.assertIn("cycle", r["issues"][0])
        self.styles = self.styles.replace('style:parent-style-name="Body"', 'style:parent-style-name="Lost"')
        d = run("diff", BEFORE, self.save(), "2", code=1)
        self.assertIn("after: missing parent style 'Lost'", d["issues"])

    def test_family_and_scope(self):
        impostor = '<style:style style:family="text" style:name="P1"><style:text-properties fo:font-size="90pt"/></style:style>'
        self.content = self.content.replace("</office:automatic-styles>", impostor + "</office:automatic-styles>")
        self.styles = self.styles.replace("</office:document-styles>", '<office:automatic-styles><style:style style:family="paragraph" style:name="P1"/></office:automatic-styles></office:document-styles>')
        r = run("inspect", self.save(), "2")
        self.assertEqual(r["chain"][-1]["member"], "content.xml")
        self.assertEqual(r["properties"]["style:text-properties/fo:font-size"][-1]["value"], "11pt")
        self.content = self.content.replace('text:style-name="P1"', 'text:style-name="Absent"')
        self.assertIn("missing paragraph", run("inspect", self.save(), "2", code=1)["issues"][0])

    def test_member_local_auto_and_global_common_fallback(self):
        foreign = '<office:automatic-styles><style:style style:family="paragraph" style:name="HeaderOnly"><style:paragraph-properties fo:margin-left="9cm"/></style:style></office:automatic-styles>'
        self.styles = self.styles.replace("</office:document-styles>", foreign + "</office:document-styles>")
        self.content = self.content.replace('text:style-name="P1"', 'text:style-name="HeaderOnly"')
        r = run("inspect", self.save(), "2", code=1)
        self.assertIn("missing paragraph style 'HeaderOnly'", r["issues"])
        self.assertEqual([row["value"] for row in r["properties"][INDENT]], ["0cm"])
        self.styles = self.styles.replace('style:name="Field"', 'style:name="HeaderOnly"')
        r = run("inspect", self.save(), "2")
        self.assertEqual((r["chain"][-1]["kind"], r["properties"][INDENT][-1]["value"]),
                         ("named", "0.8cm"))

    def test_tab_list_inherit_replace_clear_vs_absent(self):
        file = ROOT / "examples/tab-stops.odt"
        key = "style:paragraph-properties/style:tab-stops"
        inherited, replaced, cleared, absent = [run("inspect", file, str(i))["properties"] for i in range(1, 5)]
        self.assertEqual([r["name"] for r in inherited[key]], ["Survey"])
        self.assertEqual([v["style:position"] for v in inherited[key][-1]["value"]], ["2cm", "4cm"])
        self.assertEqual(inherited[key][-1]["value"][1]["style:leader-style"], "dotted")
        self.assertEqual(replaced[key][-1]["value"], [{"style:position": "3cm", "style:type": "left"}])
        self.assertEqual([r["name"] for r in cleared[key]], ["Survey", "Reset"])
        self.assertEqual(cleared[key][-1]["value"], [])
        self.assertNotIn(key, absent)
        self.assertEqual(run("diff", file, file, "2", "--after-number", "3")["changes"][key]["change"], "value")
        self.assertEqual(run("diff", file, file, "3", "--after-number", "4")["changes"][key]["change"], "removed")
        self.assertIn("clear explicit stops", run("inspect", file, "3", structured=False))

    def test_tab_list_same_values_new_source_and_invalid_stop(self):
        sample = ROOT / "examples/tab-stops.odt"
        key = "style:paragraph-properties/style:tab-stops"
        with ZipFile(sample) as archive:
            self.content = archive.read("content.xml").decode()
            self.styles = archive.read("styles.xml").decode()
        self.styles = self.styles.replace('style:name="Survey"', 'style:name="Observed"')
        self.content = self.content.replace('"Survey"', '"Observed"')
        self.styles = self.styles.replace('"Survey"', '"Observed"')
        change = run("diff", sample, self.save(), "6")["changes"][key]
        self.assertEqual(change["change"], "source")
        self.styles = self.styles.replace('style:position="2cm"', '')
        self.assertIn("tab-stop is missing style:position", run("inspect", self.save(), "6", code=2))

    def test_package_and_selection_errors(self):
        self.assertIn("outside", run("inspect", BEFORE, "0", code=2))
        self.assertIn("outside", run("diff", BEFORE, AFTER, "3", "--after-number", "0", code=2))
        self.file.write_bytes(b"damaged")
        self.assertIn("error:", run("list", self.file, code=2))
        self.content = "<bad>"
        self.assertIn("content.xml", run("list", self.save(), code=2))

    def test_duplicate_style(self):
        self.styles = self.styles.replace('style:name="ReportTitle"', 'style:name="Body"')
        self.assertIn("duplicate", run("list", self.save(), code=2))
