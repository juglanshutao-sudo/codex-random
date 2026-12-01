import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tarfile
import tempfile
import unittest

from tar_link_map import PlanError, iter_entries, scan


BASE = Path(__file__).resolve().parent


def write_tar(path, records):
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as archive:
        for kind, name, value in records:
            entry = tarfile.TarInfo(name)
            entry.type = kind
            data = None
            if kind == tarfile.REGTYPE:
                entry.size = len(value)
                data = io.BytesIO(value)
            elif kind in (tarfile.LNKTYPE, tarfile.SYMTYPE):
                entry.linkname = value
            elif kind == tarfile.DIRTYPE:
                entry.mode = 0o755
            archive.addfile(entry, data)


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.archive = self.base/"input.tar"

    def test_example(self):
        report = scan(BASE/"examples/edition.tar").report()
        self.assertEqual(report["records"][4]["source"], 3)
        self.assertEqual(report["records"][3]["replaces"], 2)
        self.assertEqual(report["cohorts"][0]["names"], ["edition/proof", "edition/review"])
        self.assertEqual(report["live_payload_bytes"], 19)

    def test_empty_root_and_directories(self):
        for records in ([], [(b"5", "./", None), (b"5", "a", None), (b"5", "./a", None)]):
            write_tar(self.archive, records)
            self.assertEqual(scan(self.archive).report()["live_inodes"], 0)

    def test_member_errors(self):
        cases = [
            ([(b"1","alias","missing")], "no earlier"),
            ([(b"0","a",b"x"),(b"1","a","a")], "self-link"),
            ([(b"5","d",None),(b"0","d",b"x")], "collides"),
            ([(b"0","f",b""),(b"5","f",None)], "collides"),
            ([(b"0","f",b""),(b"0","f/item",b"")], "used as a directory"),
            ([(b"0","folder/item",b""),(b"1","folder","folder/item")], "collides"),
            ([(b"2","alias","origin")], "unsupported member"),
            ([(b"0","../out",b"")], "parent traversal"),
            ([(b"0","/rootname",b"")], "relative path"),
            ([(b"0","bad\tname",b"")], "printable"),
        ]
        for records, message in cases:
            with self.subTest(records=records):
                write_tar(self.archive, records)
                with self.assertRaisesRegex(PlanError, message):
                    scan(self.archive)

    def test_broken_archives(self):
        write_tar(self.archive, [(b"0","good",b"some")])
        data = self.archive.read_bytes()
        damaged = bytearray(data)
        damaged[2] ^= 1
        for blob, message in [(data[:512], "truncated"), (data[:1536], "second zero"),
                              (data[:-1], "partial block"), (data + b"Z"*512, "nonzero"),
                              (bytes(damaged), "checksum"), (b"a"*512, "ustar")]:
            with self.subTest(message=message):
                self.archive.write_bytes(blob)
                with self.assertRaisesRegex(PlanError, message):
                    scan(self.archive)

    def test_long_prefix_and_normalization(self):
        parent = "long-folder-" * 8
        name = parent + "/entry-" + "x"*20
        write_tar(self.archive, [(b"0", name, b"abc"), (b"1", "./alias", "./alias-source"),
                                 (b"0", "alias-source", b"")])
        with self.assertRaisesRegex(PlanError, "no earlier"):
            scan(self.archive)
        write_tar(self.archive, [(b"0",name,b"abc"),(b"0","./one",b"abc"),(b"1","alias","one")])
        self.assertEqual(scan(self.archive).report()["cohorts"][0]["names"], [name])

    def test_no_payload_reads(self):
        write_tar(self.archive, [(b"0","payload",b"x"*100000)])
        class Spy(io.BytesIO):
            def read(self, size=-1):
                start = self.tell()
                chunk = super().read(size)
                if chunk and start < 100512 and start + len(chunk) > 512:
                    raise AssertionError("payload read")
                return chunk
        blob = self.archive.read_bytes()
        self.assertEqual(len(list(iter_entries(Spy(blob), len(blob)))), 1)

    def test_cli_protocol(self):
        bad = subprocess.run([sys.executable, BASE/"tar_link_map.py", self.archive],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, "")
        self.assertIn("tar-link-map:", bad.stderr)
        data = subprocess.check_output([sys.executable, BASE/"tar_link_map.py", "--json",
                                       BASE/"examples/edition.tar"], text=True)
        self.assertEqual(json.loads(data)["live_inodes"], 3)

    def test_gnu_tar_create(self):
        original = self.base/"source"
        original.mkdir()
        (original/"alpha").write_bytes(b"identical")
        (original/"beta").hardlink_to(original/"alpha")
        (original/"gamma").write_bytes(b"identical")
        subprocess.run(["tar", "--format=ustar", "-cf", self.archive, "-C", original,
                        "alpha", "beta", "gamma"], check=True,
                       env=dict(os.environ, TAR_OPTIONS="", LC_ALL="C"))
        result = scan(self.archive).report()
        self.assertEqual([x["names"] for x in result["cohorts"]], [["alpha","beta"],["gamma"]])

    def test_24_seeded_gnu_restores(self):
        for seed in range(24):
            rng = random.Random(seed)
            names = ["aa", "library/bb", "cc", "dd", "library/ee", "ff"]
            defined = set()
            records = []
            for num in range(24):
                name = rng.choice(names)
                eligible = sorted(defined - {name})
                if eligible and rng.random() < .6:
                    records.append((b"1",name,rng.choice(eligible)))
                else:
                    records.append((b"0",name,f"seed={seed},generation={num}".encode()))
                defined.add(name)
            write_tar(self.archive, records)
            report = scan(self.archive).report()
            dest = self.base/f"restore-{seed}"
            dest.mkdir()
            subprocess.run(["tar","--unlink-first","-xf",self.archive,"-C",dest],
                           check=True, env=dict(os.environ, TAR_OPTIONS="", LC_ALL="C"))
            observed = {}
            for path in dest.rglob("*"):
                if path.is_file():
                    key = (path.stat().st_dev, path.stat().st_ino)
                    observed.setdefault(key,[]).append(path.relative_to(dest).as_posix())
            groups = sorted(sorted(group) for group in observed.values())
            self.assertEqual(groups, sorted(group["names"] for group in report["cohorts"]))
            for group in report["cohorts"]:
                original = records[group["origin"]-1][2]
                self.assertEqual((dest/group["names"][0]).read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
