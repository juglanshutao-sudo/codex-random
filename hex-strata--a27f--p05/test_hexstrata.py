from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import hexstrata


TOOL = Path(__file__).with_name("hexstrata.py")
EOF = ":00000001FF"


def record(kind, offset, data):
    payload = bytes([len(data)]) + offset.to_bytes(2, 'big') + bytes([kind]) + data
    return ':' + (payload + bytes([-sum(payload) % 256])).hex().upper()


class Workflows(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.a = self.make("a.hex", record(4, 0, bytes.fromhex("0001")),
                           record(0, 0, b"ABC"), record(0, 5, b"M"), EOF)
        self.b = self.make("b.hex", record(2, 0, bytes.fromhex("1000")),
                           record(0, 1, b"BX"), EOF)
        self.zip = self.dir / "audit.zip"

    def make(self, name, *lines):
        p = self.dir / name
        p.write_text("\n".join(lines) + "\n", encoding="ascii")
        return p

    def run_tool(self, *args):
        return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                              capture_output=True, text=True, check=False, timeout=10)

    def rows(self, *args):
        proc = self.run_tool("inspect", *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines()]

    def export(self, *args, start="0x10000", stop="0x10006"):
        return self.run_tool("export", self.a, self.b, "--start", start, "--end", stop,
                             "--output", self.zip, *args)

    def test_report_separates_identical_and_different_overlap_and_holes(self):
        rows = self.rows(self.a, self.b)
        spans = [(r["start"], r["end"], r["state"]) for r in rows if r["type"] == "range"]
        self.assertEqual(spans, [(65536,65537,"single"),(65537,65538,"agree"),
                                 (65538,65539,"conflict"),(65539,65541,"hole"),(65541,65542,"single")])
        dispute, = [r for r in rows if r["type"] == "conflict"]
        self.assertEqual(dispute["address"], 0x10002)
        self.assertEqual(dispute["offers"], [[0,2,2,67],[1,2,1,88]])
        self.assertIsNone(dispute["winner"])
        self.assertEqual(rows[-1]["counts"], {"single":2, "agree":1, "conflict":1, "hole":2})

    def test_export_writes_window_bytes_and_selected_source(self):
        for policy, expected, chosen in [("first",b"ABC..M",0),("last",b"ABX..M",1)]:
            with self.subTest(policy=policy):
                result = self.export("--policy",policy,"--fill","0x2e")
                self.assertEqual(result.returncode, 0, result.stderr)
                with zipfile.ZipFile(self.zip) as z:
                    self.assertEqual(z.read("image.bin"), expected)
                    rows = [json.loads(s) for s in z.read("audit.jsonl").splitlines()]
                self.assertEqual(rows[-1]["image_sha256"], hashlib.sha256(expected).hexdigest())
                self.assertEqual(next(r["winner"] for r in rows if r["type"]=="conflict"),chosen)
                self.zip.unlink()

    def test_default_conflict_refusal_and_scope(self):
        err = self.export()
        self.assertEqual(err.returncode, 2)
        self.assertIn("0x00010002", err.stderr.lower())
        self.assertFalse(self.zip.exists())
        ok = self.export(stop="0x10002")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        with zipfile.ZipFile(self.zip) as z:
            self.assertEqual(z.read('image.bin'), b'AB')

    def test_malformed_records_rejected_even_outside_window(self):
        for bad, label in [([":0100000042BE",EOF],"checksum"),([":01000000FF",EOF],"length"),
                          ([record(6,0,b""),EOF],"type"),([":00 000001FF"],"syntax"),
                          ([record(4,1,b"ab"),EOF],"offset"),([record(5,0,b"a"),EOF],"length"),
                          ([record(0,0,b"a")],"EOF"),([EOF,EOF],"EOF"),(["A"*10000],"long")]:
            with self.subTest(label=label):
                self.b=self.make("bad.hex",*bad)
                result=self.export(start="4", stop="5")
                self.assertEqual(result.returncode,2)
                self.assertIn(label.lower(),result.stderr.lower())
                self.assertFalse(self.zip.exists())

    def test_wrapping_depends_on_record_mode_and_base_resets_between_files(self):
        f = self.make("mixed.hex",record(2,0,bytes.fromhex('1000')),record(0,65535,b'AB'),
                      record(4,0,bytes.fromhex('ffff')),record(0,65535,b'XY'),
                      record(3,0,bytes.fromhex('12345678')),record(5,0,bytes.fromhex('ffeeddcc')),EOF)
        g = self.make("reset.hex",record(0,0,b'Z'),EOF)
        rows=self.rows(f,g)
        self.assertEqual([r['start'] for r in rows if r['type']=='range' and r['state']!='hole'],
                         [0,0x10000,0x1ffff,0xffffffff])
        dispute=next(r for r in rows if r['type']=='conflict')
        self.assertEqual(dispute['offers'],[[0,4,1,89],[1,1,0,90]])
        entries=[(r['kind'],r['data']) for r in rows if r['type']=='entry']
        self.assertEqual(entries, [('03','12345678'),('05','ffeeddcc')])
        self.assertEqual(rows[-1]['counts']['hole'],2**32-4)

    def test_limits_ranges_and_existing_output_preserved(self):
        for start,stop in [('-1','1'), ('0','0x100000001'), ('2','2'), ('3','2'), ('0','0x10000000')]:
            with self.subTest(start=start,stop=stop):
                p=self.export(start=start,stop=stop)
                self.assertEqual(p.returncode,2)
                self.assertFalse(self.zip.exists())
        self.zip.write_bytes(b'prior')
        self.assertEqual(self.export('--policy','last').returncode,2)
        self.assertEqual(self.zip.read_bytes(),b'prior')

    def test_eof_only_inspection_and_blank_window(self):
        f=self.make("empty.hex",EOF)
        self.assertEqual(self.rows(f)[-1]["counts"]["hole"],0)
        opts=("--start","10","--end","13")
        self.assertEqual(self.rows(f,*opts)[-1]["counts"]["hole"],3)
        self.assertEqual(self.run_tool("inspect",f,"--start","0").returncode,2)

    def test_streamed_report_can_cross_zip64_limit(self):
        args = ["export", str(self.a), str(self.b), "--start", "65536", "--end", "65542",
                "--policy", "first", "--output", str(self.zip)]
        with patch.object(zipfile, "ZIP64_LIMIT", 600), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(hexstrata.main(args), 0)
            with zipfile.ZipFile(self.zip) as z:
                self.assertGreater(len(z.read("audit.jsonl")), 600)
                self.assertEqual(z.read("image.bin"), b"ABC\xff\xffM")
            previous = self.zip.read_bytes()
            self.assertEqual(hexstrata.main(args), 2)
            self.assertEqual(self.zip.read_bytes(), previous)

    def test_verify_replays_image_audit_and_source_hashes(self):
        self.assertEqual(self.export("--policy","last").returncode,0)
        args=("verify",self.zip,self.a,self.b)
        ok=self.run_tool(*args)
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["size"],6)
        pristine=self.zip.read_bytes()
        with zipfile.ZipFile(self.zip) as archive:
            image=archive.read("image.bin")
            log=archive.read("audit.jsonl")
        # Rewriting the ZIP recomputes its ordinary CRC. Replay must still fail.
        for flaw, audit, data in [("payload",log,image[:-1]+b"N"),
                                  ("origin",log.replace(b'[0,2,2,67]',b'[0,2,1,67]'),image),
                                  ("trailing audit",log+b'x',image),
                                  ("bogus header",b'{"start":false}\n'+log,image)]:
            with self.subTest(flaw=flaw):
                with zipfile.ZipFile(self.zip,'w') as z:
                    z.writestr("audit.jsonl",audit)
                    z.writestr("image.bin",data)
                result=self.run_tool(*args)
                self.assertEqual(result.returncode,2)
                self.assertNotIn("Traceback",result.stderr)
        self.zip.write_bytes(pristine)
        self.a.write_bytes(self.a.read_bytes().lower())
        self.assertEqual(self.run_tool(*args).returncode,2)

    def test_zip_is_reproducible_without_filesystem_timestamps(self):
        self.assertEqual(self.export("--policy","last").returncode,0)
        with zipfile.ZipFile(self.zip) as z:
            self.assertEqual({m.date_time for m in z.infolist()}, {(1980,1,1,0,0,0)})
        first=self.zip.read_bytes()
        self.zip.unlink()
        self.assertEqual(self.export("--policy","last").returncode,0)
        self.assertEqual(self.zip.read_bytes(),first)

    def test_duplicate_records_within_file_and_ordered_inputs(self):
        f=self.make("dups.hex",record(0,4,b'A'),record(0,4,b'B'),EOF)
        g=self.make("third.hex",record(0,4,b'A'),EOF)
        rows=self.rows(g,f,"--policy","last")
        d=next(r for r in rows if r["type"]=="conflict")
        self.assertEqual(d["offers"],[[0,1,0,65],[1,1,0,65],[1,2,0,66]])
        self.assertEqual(d["winner"],2)


if __name__=="__main__":
    unittest.main()
