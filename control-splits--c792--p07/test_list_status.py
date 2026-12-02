from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as E

from test_splits import DATA, HERE


class ListStatusTests(unittest.TestCase):
    def run_status(self, status, *args):
        root = E.fromstring(DATA)
        if status is None:
            del root.attrib["status"]
        else:
            root.set("status", status)
        with TemporaryDirectory(dir=HERE) as directory:
            path = Path(directory, "event.xml")
            path.write_bytes(E.tostring(root))
            return subprocess.run([sys.executable, str(HERE/"splits.py"), str(path), *args],
                                  text=True, capture_output=True)

    def test_delta_never_emits_standings(self):
        for options in [(), ("--json",), ("--list",)]:
            response = self.run_status("Delta", *options)
            self.assertEqual(response.returncode, 2)
            self.assertEqual(response.stdout, "")
            self.assertIn("changes only", response.stderr)

    def test_unknown_status_denied(self):
        response = self.run_status("Final", "--json")
        self.assertEqual(response.returncode, 2)
        self.assertIn("Unknown ResultList status", response.stderr)

    def test_snapshot_qualified_in_both_outputs_and_inventory(self):
        data = json.loads(self.run_status("Snapshot", "--json").stdout)
        self.assertEqual(data["result_list_status"], "Snapshot")
        self.assertIn("provisional", data["standings_scope"])
        for options in [(), ("--list",)]:
            self.assertIn("provisional", self.run_status("Snapshot", *options).stdout)

    def test_absent_status_uses_iof_default(self):
        self.assertEqual(json.loads(self.run_status(None, "--json").stdout)["result_list_status"], "Complete")
        self.assertIn("Complete list", self.run_status(None).stdout)
