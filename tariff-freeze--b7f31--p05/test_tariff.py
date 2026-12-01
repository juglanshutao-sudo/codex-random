import bz2
import gzip
import io
import itertools
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

import tariff_freeze as tf


def archive(*rows):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as tar:
        for path, content, attrs in rows:
            member = tarfile.TarInfo(path)
            for key, value in attrs.items():
                setattr(member, key, value)
            member.size = len(content)
            tar.addfile(member, io.BytesIO(content))
    return data.getvalue()


def row(name, data=b"test", **attrs):
    return name, data, attrs


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)

    def put(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def compare(self, a, b):
        return tf.compare(tf.snapshot(self.put("a", a)), tf.snapshot(self.put("b", b)))

    def invoke(self, *args):
        return subprocess.run([sys.executable, tf.__file__, *map(str, args)], capture_output=True)

    def test_all_release_axes(self):
        a = archive(row("readme"), row("bin/app", b"v1"), row("gone"))
        b = archive(row("bin/app", b"v2", mode=0o755, uid=42, mtime=123), row("readme"), row("new"))
        r = self.compare(a, b)
        self.assertEqual(r["counts"], dict(added=1, removed=1, mode=1, order=1, owner=1, payload=1, time=1))
        delta = next(item["delta"] for item in r["changes"] if item["path"] == "bin/app")
        self.assertEqual(delta["mode"], ["0644", "0755"])
        self.assertEqual(delta["uid"], [0, 42])

    def test_repeated_versions_can_move_and_be_inserted(self):
        a = archive(row("dup", b"a"), row("dup", b"b"), row("untouched"))
        b = archive(row("dup", b"c"), row("dup", b"b"), row("dup", b"a"), row("untouched"))
        r = self.compare(a, b)
        self.assertEqual(r["counts"], {"added": 1, "order": 1})
        self.assertEqual(r["changes"][0]["right"]["occurrence"], 1)

    def test_permutations_agree_with_exhaustive_move_oracle(self):
        for perm in itertools.permutations(range(5)):
            pairs = [(tf.Entry("", 1, i+1, {}), tf.Entry("", 1, v+1, {}), "") for i,v in enumerate(perm)]
            subsequences = (s for k in range(6) for s in itertools.combinations(perm, k))
            longest = max(len(s) for s in subsequences if list(s) == sorted(s))
            self.assertEqual(len(tf.order_witness(pairs)), 5 - longest)

    def test_insertion_does_not_move_survivors(self):
        self.assertEqual(self.compare(archive(row("a"),row("b")), archive(row("x"),row("a"),row("b")))["counts"],
                         {"added": 1})

    def test_link_targets_and_fractional_pax(self):
        a = archive(row("current", b"", type=tarfile.SYMTYPE, linkname="/outside"),
                    row("doc", pax_headers={"mtime":"1700000000.000000001", "vendor.foo":"1"}))
        b = archive(row("current", b"", type=tarfile.SYMTYPE, linkname="../other"),
                    row("doc", pax_headers={"mtime":"1700000000.000000002", "vendor.foo":"2"}))
        self.assertEqual(self.compare(a, b)["counts"], {"link": 1, "time": 1, "pax": 1})

    def test_empty_and_compressed_archives(self):
        raw = archive()
        for encoded in (gzip.compress(raw, mtime=0), bz2.compress(raw), lzma.compress(raw)):
            self.assertEqual(self.compare(raw, encoded)["verdict"], "representation-only")
            self.assertEqual(self.compare(encoded, encoded)["verdict"], "identical")

    def test_failure_has_no_partial_json_or_traceback(self):
        good = archive(row("a"), row("b"))
        a = self.put("a", good)
        for bad in (b"junk", good[:700], good[:1024] + b"X" * 512 + good[1536:],
                    good + b"extra", gzip.compress(good)[:-5]):
            proc = self.invoke("--json", a, self.put("bad", bad))
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertEqual(proc.stdout, b"")
            self.assertNotIn(b"Traceback", proc.stderr)
        self.assertEqual(self.invoke(self.work / "absent", a).returncode, 2)

    def test_cli_and_gnu_tar_demo(self):
        script = Path(tf.__file__).parent / "examples/build_pair.py"
        subprocess.run([sys.executable, str(script), str(self.work)], check=True)
        a, b = self.work/"build-a.tar", self.work/"build-b.tar"
        self.assertEqual(self.invoke(a, a).returncode, 0)
        proc = self.invoke(a, b, "--json")
        self.assertEqual(proc.returncode, 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report["counts"], {"payload":1, "owner":2, "time":2, "order":1})


if __name__ == "__main__":
    unittest.main()
