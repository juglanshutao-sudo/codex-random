import base64
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

from binary2 import FormatError
from nullspine import extract
from votxml import Base64Sink

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, data=None):
    return subprocess.run([sys.executable, str(ROOT/"nullspine.py"), *args],
                          input=data, capture_output=True)


def document(fields, wire, attrs=""):
    return (f'<VOTABLE><RESOURCE><TABLE {attrs}>{fields}<DATA><BINARY2><STREAM encoding="base64">'
            + base64.b64encode(wire).decode() + '</STREAM></BINARY2></DATA></TABLE></RESOURCE></VOTABLE>').encode()


class CommandLine(unittest.TestCase):
    def test_review_case_and_collision(self):
        fields = ''.join(f'<FIELD name="{n}" datatype="unsignedByte"/>' for n in ("count","count","#1"))
        xml = document(fields, b"\x00\x08\x09\x0a")
        result = cli("-", data=xml)
        self.assertEqual((result.returncode, result.stdout),(0,b'{"#1":8,"#2":9,"#3":10}\n'))
        self.assertEqual(cli("-", "-c", "count", data=xml).returncode, 2)
        self.assertEqual(cli("-", "-c", "#2", data=xml).stdout, b'{"#2":9}\n')

    def test_atomic_replacement_and_rollback(self):
        fields = '<FIELD name="count" datatype="unsignedByte"/>'
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"out.jsonl"
            target.write_text("previous\n")
            bad = document(fields,b"\x00\x08\x00")
            result = cli("-", "-o", str(target), data=bad)
            self.assertEqual(result.returncode,2)
            self.assertIn(b"row 2, column 1 (count) payload at byte 3: need 1, have 0",result.stderr)
            self.assertEqual(target.read_text(),"previous\n")
            self.assertEqual(list(Path(tmp).iterdir()),[target])
            good = document(fields,b"\x00\x08\x00\x09")
            result = cli("-", "-o", str(target), data=good)
            self.assertEqual((result.returncode,result.stdout),(0,b""))
            self.assertEqual(target.read_text(),'{"count":8}\n{"count":9}\n')

    def test_catalog_without_decoding_unrelated_stream(self):
        root = ET.parse(ROOT/"examples/survey.vot").getroot()
        target = root.find(".//{*}STREAM")
        target.text = "bad!data"
        data = ET.tostring(root)
        view = list(extract(io.BytesIO(data),None,None,True))
        self.assertEqual([(r["ID"],r["format"]) for r in view],[("exposure","BINARY2"),("stars","BINARY2")])
        self.assertEqual(len(list(extract(io.BytesIO(data),"stars",["snr"],False))),3)
        with self.assertRaisesRegex(FormatError,"invalid base64"):
            list(extract(io.BytesIO(data),"exposure",None,False))

    def test_quartets_across_arbitrary_chunks(self):
        wire = bytes(range(255))*3+b"xy"
        encoded = base64.b64encode(wire).decode()
        for width in (1,2,5,7,64):
            out = io.BytesIO()
            sink = Base64Sink(out)
            for i in range(0,len(encoded),width):
                sink.feed("\n" + encoded[i:i+width])
            sink.finish()
            self.assertEqual(out.getvalue(),wire)
        for broken in ("YQ==AA", "YQ==AAAA", "A", "##", "YW==YQ=="):
            with self.subTest(broken=broken), self.assertRaises(FormatError):
                sink = Base64Sink(io.BytesIO())
                for c in broken:
                    sink.feed(c)
                sink.finish()

    def test_checked_counts_and_remote_streams(self):
        fields = '<FIELD name="count" datatype="unsignedByte"/>'
        xml = document(fields,b"\x00\x07", 'nrows="2"')
        with self.assertRaisesRegex(FormatError,"expected 2 rows, decoded 1"):
            list(extract(io.BytesIO(xml),None,None,False))
        with self.assertRaisesRegex(FormatError,"inline base64"):
            list(extract(io.BytesIO(xml.replace(b'encoding=',b'href="file:///unused" encoding=')),None,None,False))
        with self.assertRaisesRegex(FormatError,"nonzero padding"):
            list(extract(io.BytesIO(document(fields,b"\x01\x00")),None,None,False))


if __name__ == "__main__":
    unittest.main()
