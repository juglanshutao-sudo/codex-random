import json
from pathlib import Path
from tempfile import TemporaryDirectory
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


if __name__=="__main__":
    unittest.main()
