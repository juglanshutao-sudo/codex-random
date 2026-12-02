"""Independent fixture construction and dpkg baselines; package members are never run."""
import gzip
import hashlib
import io
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from archives import InputError, read_package
from debdelta import compare
from examples.build import build

ROOT = Path(__file__).resolve().parent
LEFT = ROOT / "examples/left.deb"
RIGHT = ROOT / "examples/right.deb"


def output(*argv):
    return subprocess.check_output(argv)


def tar(entries):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as out:
        for name, body, attrs in entries:
            item = tarfile.TarInfo(name)
            item.size = len(body)
            for k, v in attrs.items():
                setattr(item, k, v)
            out.addfile(item, io.BytesIO(body))
    return buf.getvalue()


def ar(out, members):
    with tempfile.TemporaryDirectory(prefix="p14-test-ar-") as tmp:
        for name, data in members:
            (Path(tmp) / name).write_bytes(data)
        subprocess.run(["ar", "rcD", out, *(n for n, _ in members)], cwd=tmp, check=True)
    return out


def pack(out, data, control=None, extra=(), name="data.tar"):
    admin = control if control is not None else output("dpkg-deb", "--ctrl-tarfile", LEFT)
    return ar(out, [("debian-binary", b"2.0\n"), ("control.tar", admin), (name, data), *extra])


class TestDelta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="p14-test-")
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def test_independent_dpkg_reader(self):
        report = compare(read_package(LEFT), read_package(RIGHT))
        for side, source in zip(report["inputs"], (LEFT, RIGHT)):
            for role, flag in (("control", "--ctrl-tarfile"), ("data", "--fsys-tarfile")):
                self.assertEqual(side["decoded"][role]["sha256"], hashlib.sha256(output("dpkg-deb", flag, source)).hexdigest())
            self.assertEqual(side["audit"]["fields"]["package"], output("dpkg-deb", "-f", source, "Package").decode().strip())
            self.assertEqual([m["name"] for m in side["ar"]], output("ar", "t", source).decode().splitlines())
            payload = output("dpkg-deb", "--fsys-tarfile", source)
            content = subprocess.check_output(["tar", "-xOf", "-", "./usr/share/lantern/message"], input=payload)
            self.assertEqual(side["audit"]["md5sums"]["checks"][0]["actual"], hashlib.md5(content).hexdigest())
        script = next(f for f in report["findings"] if f["kind"] == "maintainer-script")
        self.assertEqual(script["fields"]["sha256"], [hashlib.sha256(output("dpkg-deb", "-I", p, "postinst")).hexdigest() for p in (LEFT, RIGHT)])
        self.assertEqual([i["audit"]["md5sums"]["checks"][0]["status"] for i in report["inputs"]], ["match", "mismatch"])
        kinds = {f["kind"] for f in report["findings"]}
        self.assertTrue({"conffile-declaration", "conffile-default", "installed-attributes", "installed-content"} <= kinds)

    def test_repeat_build(self):
        build(self.out)
        for p in (LEFT, RIGHT):
            self.assertEqual(p.read_bytes(), (self.out / p.name).read_bytes())

    def test_same_tar_different_codecs(self):
        data = output("dpkg-deb", "--fsys-tarfile", LEFT)
        a = read_package(pack(self.out / "a.deb", data))
        zstd = subprocess.run(["zstd", "-q", "-c"], input=data, capture_output=True, check=True).stdout
        for suffix, encoded in (("gz", gzip.compress(data, mtime=0)), ("xz", lzma.compress(data)), ("zst", zstd)):
            with self.subTest(codec=suffix):
                path = pack(self.out / (suffix + ".deb"), encoded, name="data.tar." + suffix)
                self.assertEqual(output("dpkg-deb", "--fsys-tarfile", path), data)
                rows = compare(a, read_package(path))["findings"]
                self.assertEqual([f["kind"] for f in rows], ["compression"])
                self.assertTrue(rows[0]["decoded_equal"])

    def test_archive_order_metadata_duplicates_longpath(self):
        longname = "./usr/share/" + "l" * 140
        base = [(longname, b"first", {}), ("./a", b"second", {}), (longname, b"third", {})]
        changed = [("./a", b"second", {"mtime": 410}), base[0], (longname, b"fourth", {"mode": 0o755})]
        extras = [("_note1", b"n1"), ("_note2", b"n2")]
        a = pack(self.out / "a.deb", tar(base), extra=extras)
        b = pack(self.out / "b.deb", tar(changed), extra=extras[::-1])
        raw = bytearray(b.read_bytes())
        raw[24:36] = b"12          "
        b.write_bytes(raw)
        report = compare(read_package(a), read_package(b))
        kinds = {f["kind"] for f in report["findings"]}
        self.assertTrue({"ar-order", "ar-metadata", "tar-order", "tar-metadata", "installed-content", "installed-attributes"} <= kinds)
        row = next(f for f in report["findings"] if f["kind"] == "installed-content")
        self.assertEqual((row["path"], row["occurrence"]), (longname[1:], 2))
        self.assertIn("duplicate-payload-path", [i["issue"] for i in report["inputs"][0]["audit"]["issues"]])

    def test_malformed_and_bounded(self):
        good = output("dpkg-deb", "--fsys-tarfile", LEFT)
        damaged = bytearray(good)
        damaged[512] ^= 1
        for ix, data in enumerate([bytes(damaged), good[:700], tar([("../alien", b"x", {})]),
                                   tar([("x", b"a", {})]) + b"garbage"]):
            with self.subTest(ix=ix), self.assertRaises(InputError):
                read_package(pack(self.out / f"{ix}.deb", data))
        with self.assertRaisesRegex(InputError, "unsupported compression"):
            read_package(pack(self.out / "unknown.deb", b"x", name="data.tar.zz"))
        with self.assertRaisesRegex(InputError, "unexpected ar member"):
            read_package(ar(self.out / "bad-order.deb", [("debian-binary", b"2.0\n"), ("data.tar", good)]))
        packed = gzip.compress(bytes(64 * 1024 * 1024 + 1), compresslevel=1, mtime=0)
        with self.assertRaisesRegex(InputError, "exceeds 64 MiB"):
            read_package(pack(self.out / "large.deb", packed, name="data.tar.gz"))

    def test_control_and_hardlinks(self):
        ctrl = output("dpkg-deb", "-I", LEFT, "control")
        digest = hashlib.md5(b"ok").hexdigest()
        manifest = f"{digest}  link\n{digest}  missing\nbad\n"
        conffiles = "/etc/cfg with space\nremove-on-upgrade /target\n"
        members = [("control", ctrl, {}), ("md5sums", manifest.encode(), {}), ("conffiles", conffiles.encode(), {})]
        payload = [("./target", b"ok", {}), ("./link", b"", {"type": tarfile.LNKTYPE, "linkname": "./target"})]
        a = read_package(pack(self.out / "a.deb", tar(payload), tar(members)))
        b = read_package(pack(self.out / "b.deb", tar(payload), tar(members[:1])))
        r = compare(a, b)
        audit = r["inputs"][0]["audit"]
        self.assertEqual([c["status"] for c in audit["md5sums"]["checks"]], ["match", "missing-path"])
        self.assertEqual({i["issue"] for i in audit["issues"]}, {"missing-path", "malformed-line", "declared-path-absent", "removal-target-present"})
        self.assertFalse(r["inputs"][1]["audit"]["md5sums"]["present"])
        with self.assertRaisesRegex(InputError, "duplicate"):
            read_package(pack(self.out / "dup.deb", tar(payload), tar([*members, members[0]])))

    def test_debian_unicode_records(self):
        # dpkg and GNU md5sum read the source bytes independently of Deb Delta.
        root = self.out / "unicode"
        admin = root / "DEBIAN"
        admin.mkdir(parents=True)
        admin.chmod(0o755)
        name = "etc/zone\u2028three.conf"
        description = "portable\u2028labels"
        (root / "etc").mkdir()
        (root / name).write_bytes(b"local text\n")
        (admin / "control").write_text(
            "Package: unicode-review\nVersion: 1\nArchitecture: all\n"
            "Maintainer: Reviewer <r@example.invalid>\nDescription: " + description + "\n",
            encoding="utf-8")
        (admin / "md5sums").write_bytes(subprocess.check_output(["md5sum", name], cwd=root))
        (admin / "conffiles").write_text("/" + name + "\n", encoding="utf-8")
        file = self.out / "unicode.deb"
        output("dpkg-deb", "--root-owner-group", "-Zgzip", "--build", root, file)
        self.assertEqual(output("dpkg-deb", "-f", file, "Description"), (description + "\n").encode())
        self.assertEqual(subprocess.check_output(["md5sum", "-c", "DEBIAN/md5sums"], cwd=root),
                         (name + ": OK\n").encode())
        actual = json.loads(output(sys.executable, "-B", ROOT / "debdelta.py", "--json", file, file))
        audited = actual["inputs"][0]["audit"]
        self.assertEqual(audited["fields"]["description"], description)
        self.assertEqual(audited["issues"], [])
        self.assertEqual(audited["conffiles"]["/" + name]["status"], "valid")
        check, = audited["md5sums"]["checks"]
        self.assertEqual((check["line"], check["path"], check["status"]), (1, "/" + name, "match"))

    def test_checksum_transitions_independent_oracle(self):
        before = ROOT / "examples/before.deb"
        after = ROOT / "examples/after.deb"
        report = compare(read_package(before), read_package(after))
        transitions = {r["path"].rsplit("/", 1)[-1]: r for r in report["checksum_transitions"]}
        self.assertEqual({k: r["change"] for k, r in transitions.items()}, {
            "a": "introduced-mismatch", "b": "repaired-mismatch",
            "c": "mismatch-no-longer-verifiable", "d": "newly-observed-mismatch"})
        self.assertEqual(report["inputs"][0]["decoded"]["data"]["sha256"],
                         report["inputs"][1]["decoded"]["data"]["sha256"])
        for file, side in ((before, "left"), (after, "right")):
            lines = output("dpkg-deb", "-I", file, "md5sums").splitlines()
            stream = output("dpkg-deb", "--fsys-tarfile", file)
            for transition in transitions.values():
                for row in transition[side]["rows"]:
                    archived = subprocess.check_output(["tar", "-xOf", "-", "." + row["path"]], input=stream)
                    digest = subprocess.check_output(["md5sum"], input=archived).split()[0].decode()
                    self.assertEqual(digest, row["actual"])
                    self.assertEqual(lines[row["line"] - 1], (row["expected"] + "  " + row["path"][1:]).encode())

    def test_coverage_duplicate_and_reorder(self):
        ctrl = output("dpkg-deb", "-I", LEFT, "control")
        digest = hashlib.md5(b"ok").hexdigest()
        a = f"{digest}  a\n".encode()
        b = f"{digest}  b\n".encode()
        payload = tar([("./a", b"ok", {}), ("./b", b"ok", {})])

        def package(name, manifest):
            admin = [("control", ctrl, {})]
            if manifest is not None:
                admin.append(("md5sums", manifest, {}))
            return read_package(pack(self.out / name, payload, tar(admin)))

        base = package("base.deb", a+b)
        reordered = package("reordered.deb", b+a)
        self.assertEqual(compare(base, reordered)["checksum_transitions"], [])
        duplicated = package("dup.deb", a+a+b)
        row, = compare(base, duplicated)["checksum_transitions"]
        self.assertEqual((row["change"], row["right"]["status"]), ("verification-lost", "duplicate-declaration"))
        self.assertEqual([r["line"] for r in row["right"]["rows"]], [1, 2])
        empty = package("absent.deb", None)
        rows = compare(empty, base)["checksum_transitions"]
        self.assertTrue(all(r["left"]["status"] == "manifest-absent" and r["change"] == "verification-gained" for r in rows))
        self.assertEqual(len(rows), 2)

    def test_cli_and_report_roundtrip(self):
        for right, rc in ((LEFT, 0), (RIGHT, 1), (self.out / "absent", 2)):
            p = subprocess.run([sys.executable, "-B", ROOT / "debdelta.py", "--json", LEFT, right], capture_output=True)
            self.assertEqual(p.returncode, rc, p.stderr)
            report = json.loads(p.stdout or p.stderr)
            if rc == 2:
                self.assertIn("error", report)
            else:
                self.assertEqual(report["identical"], rc == 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
