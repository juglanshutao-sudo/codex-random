import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
from ar_shelf import ArchiveError, directory, extract


def rec(name, data):
    return (name.ljust(16) + b'0'.ljust(12) + b'0'.ljust(6)*2 + b'644'.ljust(8)
            + str(len(data)).encode().ljust(10) + b'`\n' + data + (b'\n' if len(data)%2 else b''))


class Archive(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "lib"
        self.out = self.root / "extract"

    def load(self, members):
        self.archive.write_bytes(b"!<arch>\n" + members)
        with self.archive.open("rb") as fp:
            rows = directory(fp)
            extract(fp, rows, self.out)
        return json.loads((self.out/"manifest.json").read_text())

    def test_names_bytes_occurrence_and_safe_bsd_payload(self):
        name=b"../outside-\xff"
        rows=self.load(rec(b"#1/13", name+b'\x00'+b'A') + rec(b"#1/13", name+b'\x00'+b'BC'))
        self.assertEqual([r["occurrence"] for r in rows], [1,2])
        self.assertEqual(rows[0]["name_hex"],name.hex())
        self.assertEqual([(self.out/r["file"]).read_bytes() for r in rows], [b"A",b"BC"])
        self.assertEqual(len(list(self.root.iterdir())),2)

    def test_gnu_offsets_and_metadata(self):
        table=b'one-name/\ntwo-name/\n'
        rows=self.load(rec(b"/",b'\0'*4) + rec(b"//",table) +
                       rec(b"/10",b'x') + rec(b"/0",b'') + rec(b"/10",b'zz'))
        self.assertEqual([r["kind"] for r in rows], ["symbols","names","file","file","file"])
        self.assertEqual([r["name"] for r in rows[2:]], ["two-name","one-name","two-name"])
        self.assertEqual(rows[4]["occurrence"],2)
        for r in rows[2:]:
            with self.archive.open("rb") as fp:
                fp.seek(r["data_offset"])
                self.assertEqual(fp.read(r["size"]), (self.out/r["file"]).read_bytes())

    def test_empty_and_preserve_destination(self):
        self.assertEqual(self.load(b""),[])
        with self.assertRaises(FileExistsError):
            self.load(rec(b"a/",b'x'))
        self.assertEqual((self.out/"manifest.json").read_text(), "[]\n")

    def test_invalid_before_export(self):
        table=rec(b"//",b"long/\n")
        cases=[rec(b"x/",b'odd')[:-1], rec(b"x/",b'odd')[:-1]+b'x',rec(b"#1/8",b'short'),
               table+rec(b"/1",b''),rec(b"/5",b''), b'bad', rec(b"//",b"unterminated")]
        for data in cases:
            with self.subTest(data=data),self.assertRaises(ArchiveError):
                self.load(data)
            self.assertFalse(self.out.exists())
        self.archive.write_bytes(b"!<thin>\n")
        with self.archive.open("rb") as fp,self.assertRaisesRegex(ArchiveError,'thin'):
            directory(fp)

    def cmd(self, *args):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("ar_shelf.py")),
                               *map(str, args)], capture_output=True, text=True)

    def test_pick_exact_and_failed_pick_leaves_output_untouched(self):
        self.load(rec(b"/", b"") + rec(b"obj/", b"one") + rec(b"obj/", b"two") +
                  rec(b"#1/3", b"hi\xffdata"))
        for name,args,expected in [
                ("by-index", ["--index", "2"], b"one"),
                ("by-name", ["--name","obj","--occurrence","2"], b"two"),
                ("by-hex", ["--name-hex","6869FF","--occurrence","1"], b"data")]:
            output = self.root/name
            result = self.cmd("pick", self.archive, output, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_bytes(), expected)
            output.write_bytes(b"keep me")
            self.assertEqual(self.cmd("pick", self.archive, output, *args).returncode, 2)
            self.assertEqual(output.read_bytes(), b"keep me")
        missing = self.root/"not-present"
        for args in (["--index","1"], ["--name","obj"], ["--name","obj","--occurrence","3"],
                     ["--index","2","--occurrence","2"], ["--name-hex","abc","--occurrence","1"]):
            self.assertEqual(self.cmd("pick", self.archive, missing, *args).returncode, 2)
            self.assertFalse(missing.exists())

    def test_compare_against_original_bytes_and_full_inventory(self):
        rows = self.load(rec(b"obj/",b"a") + rec(b"obj/",b"b"))
        def check():
            return self.cmd("verify",self.archive,self.out)
        self.assertEqual(json.loads(check().stdout), dict(verified=True,members=2,records=2))
        first=self.out/rows[0]["file"]
        first.write_bytes(b"b")  # same length; row 2 has the same member name
        self.assertIn("member 1",check().stderr)
        first.write_bytes(b"a")
        extra=self.out/"old.bin"
        extra.touch()
        self.assertIn("unexpected",check().stderr)
        extra.unlink()
        for field,value in [("index", True),("file","member-000002.bin"),("sha256","bad")]:
            manifest = self.out/"manifest.json"
            original = manifest.read_bytes()
            altered = json.loads(original)
            altered[0][field] = value
            manifest.write_text(json.dumps(altered))
            self.assertIn("manifest differs",check().stderr)
            manifest.write_bytes(original)
        first.unlink()
        self.assertEqual(check().returncode, 2)

    def test_empty_archive_can_be_verified(self):
        self.load(b"")
        self.assertEqual(json.loads(self.cmd("verify",self.archive,self.out).stdout)["members"],0)


if __name__=="__main__":
    unittest.main()
