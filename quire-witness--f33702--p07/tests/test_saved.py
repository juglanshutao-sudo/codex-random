import tempfile
import unittest
from pathlib import Path

from test_witness import ROOT
from test_export import run


class SavedPackets(unittest.TestCase):
    def test_shipped_packets_rebuild_byte_for_byte_from_their_inputs(self):
        for name in ("cabinet","nn241"):
            with self.subTest(packet=name), tempfile.TemporaryDirectory() as temp:
                saved = ROOT / "evidence" / name
                out = Path(temp) / "rebuilt"
                doc = saved / "input.json"
                self.assertEqual(run("export",doc,out).returncode,0)
                self.assertEqual({f.name:f.read_bytes() for f in out.iterdir()},
                                 {f.name:f.read_bytes() for f in saved.iterdir()})

