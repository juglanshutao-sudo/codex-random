import bz2
import gzip
import hashlib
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

    def test_equivalent_pax_decimal_keeps_spelling_and_real_nanoseconds(self):
        def tar(stamp):
            return archive(row("r", b"x", pax_headers={"mtime":stamp}))
        for left, right in [("1700000000.1000","1700000000.10000000"), ("-00.000","+000.0"),
                            ("-001.2500","-1.25")]:
            r = self.compare(tar(left), tar(right))
            self.assertEqual(r["verdict"], "representation-only")
            self.assertEqual(r["counts"], {})
            self.assertEqual(r["equal_time_spellings"][0]["spellings"], [left, right])
        r = self.compare(tar("1700000000.000000001"), tar("1700000000.000000002"))
        self.assertEqual(r["counts"], {"time": 1})

    def test_compressed_stream_sequences_and_tail_validation(self):
        raw = archive(row("sample", b"A" * (3 * tf.CHUNK)))
        a = self.put("plain", raw)
        for codec, compress in (("xz", lzma.compress), ("bz2", bz2.compress)):
            piece1, piece2 = compress(raw[:100]), compress(raw[100:])
            for gap, tail in [(b"", b""), (b"\0"*4, b"\0"*8)] if codec == "xz" else [(b"", b"")]:
                self.assertEqual(self.compare(raw, piece1+gap+piece2+tail)["verdict"], "representation-only")
            for tail in (b"JUNKTAIL", piece2[:8], b"\0"):
                proc = self.invoke("--json", a, self.put("bad", piece1+piece2+tail))
                self.assertEqual((proc.returncode, proc.stdout), (2, b""), proc.stderr)

    def test_empty_and_compressed_archives(self):
        raw = archive()
        for encoded in (gzip.compress(raw, mtime=0), bz2.compress(raw), lzma.compress(raw)):
            self.assertEqual(self.compare(raw, encoded)["verdict"], "representation-only")
            self.assertEqual(self.compare(encoded, encoded)["verdict"], "identical")

    def test_attribution_matches_independent_byte_digests(self):
        plain = archive(row("sample", b"read me"))
        padded = plain + bytes(512)
        later = gzip.compress(plain, mtime=1700000100)
        earlier = gzip.compress(plain, mtime=1700000000)
        for a, b, decoded, level in [
                (earlier, later, plain, "compression-only"),
                (earlier, bz2.compress(plain), plain, "compression-only"),
                (plain, lzma.compress(padded), padded, "tar-encoding"),
                (later, later, plain, "identical")]:
            r = self.compare(a, b)
            self.assertEqual(r["attribution"]["deepest_difference"], level)
            self.assertEqual(r["right"]["sha256"], hashlib.sha256(b).hexdigest())
            self.assertEqual(r["right"]["tar_sha256"], hashlib.sha256(decoded).hexdigest())
        delta = self.compare(earlier, later)["attribution"]["first_gzip_header_delta"]
        self.assertEqual(delta, {"mtime": [1700000000, 1700000100]})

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
