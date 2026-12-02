import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from test_linker import EXAMPLES, ROOT


class Inspection(unittest.TestCase):
    def inspect(self, archive, address=None):
        args = [sys.executable, "-B", ROOT / "inspect_bundle.py", archive, *EXAMPLES, "--base", "0x101"]
        if address is not None:
            args.extend(["--address", hex(address)])
        return subprocess.run(args, capture_output=True, text=True)

    def test_every_byte_source(self):
        archive = ROOT / "evidence" / "demo.zip"
        for address, kind in ((0x101,"padding"),(0x10c,"padding"),(0x104,"source"),
                              (0x106,"relocation"),(0x121,"relocation")):
            with self.subTest(address=address):
                response = self.inspect(archive, address)
                self.assertEqual(response.returncode,0,response.stderr)
                row = json.loads(response.stdout)["byte"]
                self.assertEqual(row["kind"],kind)
                if address == 0x106:
                    self.assertEqual((row["field_byte"],row["byte"],row["input_byte"]),(1,"01","00"))
                    self.assertEqual([c["decision"] for c in row["candidates"]],["overridden by strong","bound"])
                if address == 0x121:
                    self.assertEqual(row["input_byte"],"d2")
                    self.assertEqual([c["decision"] for c in row["candidates"]],
                                     ["private to another object","bound","private to another object"])
        invalid = self.inspect(archive,0x123)
        self.assertEqual(invalid.returncode,2)
        self.assertIn("outside",invalid.stderr)

    def test_forged_image_and_map(self):
        with zipfile.ZipFile(ROOT / "evidence" / "demo.zip") as archive:
            good = archive.read("image.bin")
            table = json.loads(archive.read("map.json"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "changed.zip"
            for op in ("image","map","missing","invalid","type"):
                image = good
                current = json.loads(json.dumps(table))
                if op=="image":
                    image = bytes([good[0] ^ 1]) + good[1:]
                    current["sha256"] = hashlib.sha256(image).hexdigest()
                if op=="map":
                    current["symbols"][0]["selected"] = False
                if op=="type":
                    current["patches"][1]["A"] = False
                with zipfile.ZipFile(path,"w") as archive:
                    archive.writestr("image.bin",image)
                    if op!="missing":
                        archive.writestr("map.json", "{" if op=="invalid" else json.dumps(current))
                result = self.inspect(path)
                with self.subTest(op=op):
                    self.assertEqual(result.returncode,2)
                    self.assertNotIn("Traceback",result.stderr)
                    if op=="image": self.assertIn("0x101",result.stderr)


if __name__ == "__main__":
    unittest.main()
