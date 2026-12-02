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
