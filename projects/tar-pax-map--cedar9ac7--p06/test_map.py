import io
import tarfile
import unittest

from tar_map import inspect, lookup, MapError


def archive(fmt=tarfile.PAX_FORMAT, name="index/" + "abc" * 45):
    out = io.BytesIO()
    opts = {"pax_headers": {"comment": "common"}} if fmt == tarfile.PAX_FORMAT else {}
    with tarfile.open(fileobj=out, mode="w", format=fmt, **opts) as tar:
        for i in range(2):
            entry = tarfile.TarInfo(name)
            if i == 0 and fmt == tarfile.PAX_FORMAT:
                entry.pax_headers = {"comment": "first", "AO.test": "a=b\nc"}
            entry.size = i + 2
            tar.addfile(entry, io.BytesIO(b"ABCDEFG"))
    return out.getvalue()


class TestMap(unittest.TestCase):
    def test_differential(self):
        for fmt in (tarfile.PAX_FORMAT, tarfile.GNU_FORMAT, tarfile.USTAR_FORMAT):
            name = "a/" * 60 + "b.txt" if fmt == tarfile.USTAR_FORMAT else "é" * 75
            raw = archive(fmt, name)
            r = inspect(io.BytesIO(raw))
            with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
                for m, ref in zip(r["members"], tar, strict=True):
                    self.assertEqual((m["attributes"]["path"]["value"], m["body"], m["body_size"]),
                                     (ref.name, ref.offset_data, ref.size))
            self.assertEqual(len(r["members"]), 2)
            self.assertEqual(r["segments"][0]["start"], 0)
            self.assertEqual(r["segments"][-1]["end"], len(raw))
            for row, after in zip(r["segments"], r["segments"][1:]):
                self.assertEqual(row["end"], after["start"])
                self.assertIs(lookup(r, row["end"] - 1)["segment"], row)
                self.assertIs(lookup(r, row["end"])["segment"], after)
            if fmt == tarfile.PAX_FORMAT:
                first, second = r["members"]
                self.assertEqual(first["attributes"]["comment"]["value"], "first")
                self.assertEqual(first["attributes"]["AO.test"]["value"], "a=b\nc")
                self.assertEqual(second["attributes"]["comment"]["source"], "global-pax")
                self.assertEqual(lookup(r, 1024)["member"]["index"], 0)

    def test_gnu_long_link(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w",format=tarfile.GNU_FORMAT) as tar:
            item = tarfile.TarInfo("a"*150)
            item.type = tarfile.SYMTYPE
            item.linkname = "target/"*22
            tar.addfile(item)
        r = inspect(io.BytesIO(buf.getvalue()))
        m = r["members"][0]
        for key, expected in (("path",item.name),("linkpath",item.linkname)):
            source = m["attributes"][key]
            self.assertEqual(source["value"],expected)
            hit = lookup(r,source["offset"])
            self.assertEqual(hit["record"]["key"],key)
            self.assertEqual(hit["effective_for_members"],[0])
        self.assertEqual(m["body_size"],0)

    def test_projection_and_record_queries(self):
        raw = archive()
        r = inspect(io.BytesIO(raw))
        for x in r["extensions"]:
            for rec in x["records"]:
                for pos in (rec["offset"], rec["end"] - 1):
                    hit = lookup(r,pos)
                    self.assertIs(hit["record"],rec)
                    expected = [m["index"] for m in r["members"]
                                if m["attributes"].get(rec["key"],{}).get("offset") == rec["offset"]]
                    self.assertEqual(hit["effective_for_members"],expected)
        self.assertEqual(lookup(r,512)["effective_for_members"],[1])

    def test_overridden_bad_numeric_header(self):
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w",format=tarfile.PAX_FORMAT) as t:
            info = tarfile.TarInfo("test")
            info.size = 3
            info.pax_headers = {"size": "3"}
            t.addfile(info, io.BytesIO(b"abc"))
        raw = bytearray(out.getvalue())
        h = bytearray(raw[1024:1536])
        h[124:136] = b"X"*12
        h[148:156] = b" "*8
        h[148:156] = f"{sum(h):06o}".encode() + bytes([0,32])
        raw[1024:1536] = h
        self.assertEqual(inspect(io.BytesIO(raw))["members"][0]["body_size"],3)
        with self.assertRaisesRegex(MapError, "invalid octal"):
            inspect(io.BytesIO(raw[1024:]))

    def test_damage(self):
        raw = archive()
        for bad in (b"", bytes(512), raw[:1537], raw[:-1], raw + bytes(511) + b"X",
                    b"!" + raw[1:], raw[:512] + b"0" + raw[513:]):
            with self.subTest(n=len(bad)), self.assertRaises(MapError):
                inspect(io.BytesIO(bad))
        r = inspect(io.BytesIO(raw))
        for p in (-1, len(raw)):
            with self.assertRaises(MapError):
                lookup(r, p)


if __name__ == "__main__":
    unittest.main()
