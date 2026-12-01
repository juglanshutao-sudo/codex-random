import csv
import io
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/ne_110m_geographic_lines.shp"


class Dataset(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "lines.shp"
        for ext in (".shp", ".shx", ".dbf"):
            shutil.copyfile(SOURCE.with_suffix(ext), self.base.with_suffix(ext))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "shapeledger.py"), str(self.base), *args],
                              text=True, capture_output=True)

    def pack(self, ext, addr, fmt, value):
        path = self.base.with_suffix(ext)
        data = bytearray(path.read_bytes())
        struct.pack_into(fmt, data, addr, value)
        path.write_bytes(data)

    def report(self, code):
        result = self.cli("-f","json")
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_real_geometry_and_csv(self):
        rep = self.report(0)
        self.assertEqual([r["points"] for r in rep["records"]], [362,361,365,362,362,587])
        out = self.base.with_name("ledger.csv")
        self.assertEqual(self.cli("-f","csv","-o",str(out)).returncode, 0)
        row = list(csv.DictReader(io.StringIO(out.read_text())))[5]
        self.assertEqual((row["parts"],row["target_byte"],row["dbf_byte"]),("5","29372","32790"))

    def test_offset_and_length(self):
        self.pack(".shx",108,">i",2975)
        self.pack(".shx",112,">i",2911)
        self.assertEqual([(d["code"],d["byte"],d["expected"],d["actual"]) for d in self.report(1)["diagnostics"]],
                         [("index_offset",108,5948,5950),("index_length",112,5824,5822)])

    def test_geometry(self):
        self.pack(".shp",152,"<i",1)
        self.assertEqual(self.report(1)["diagnostics"][0]["code"], "part_start")
        self.pack(".shp",148,"<i",2000000000)
        self.assertEqual(self.report(1)["diagnostics"][0]["code"], "geometry_size")

    def test_null_deleted_and_point(self):
        data = self.base.read_bytes()
        bodies = [struct.pack("<i",0),struct.pack("<idd",1,2.,3.)]
        shp = bytearray(data[:100])
        shx = bytearray(data[:100])
        for i, body in enumerate(bodies,1):
            shx.extend(struct.pack(">ii",len(shp)//2,len(body)//2))
            shp.extend(struct.pack(">ii",i,len(body)//2)+body)
        for blob, ext in [(shp,".shp"), (shx,".shx")]:
            struct.pack_into(">i",blob,24,len(blob)//2)
            struct.pack_into("<i",blob,32,1)
            self.base.with_suffix(ext).write_bytes(blob)
        path = self.base.with_suffix(".dbf")
        data = bytearray(path.read_bytes()[:1185+2*6321])
        struct.pack_into("<I",data,4,2)
        data[1185] = 42
        path.write_bytes(data)
        self.assertEqual([(r["type"],r["attribute_state"]) for r in self.report(0)["records"]],
                         [("Null","deleted"),("Point","active")])

    def test_truncated_and_missing(self):
        self.base.write_bytes(self.base.read_bytes()[:-7])
        self.base.with_suffix(".shx").unlink()
        path = self.base.with_suffix(".dbf")
        path.write_bytes(path.read_bytes()[:-12])
        codes = {d["code"] for d in self.report(1)["diagnostics"]}
        self.assertTrue({"record_length","missing_file","dbf_partial","attribute_count"} <= codes)

    def test_input_preserved(self):
        before = self.base.read_bytes()
        self.assertEqual(self.cli("-o",str(self.base)).returncode,2)
        self.assertEqual(before,self.base.read_bytes())

    def test_bad_markers(self):
        self.pack(".dbf",7506,"B",127)
        finding = self.report(1)["diagnostics"][0]
        self.assertEqual((finding["code"],finding["record"],finding["byte"]),("deletion_marker",2,7506))


if __name__ == "__main__":
    unittest.main()
