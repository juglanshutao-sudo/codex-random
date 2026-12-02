import gettext
import io
import struct
import unittest

from examples.make_catalog import ENTRIES, SLOTS, build
from mo_trail import Catalog, CatalogError, gettext_hash


class TrailTests(unittest.TestCase):
    def test_both_endians_against_python(self):
        for endian in "<>":
            blob = build(endian)
            reference = gettext.GNUTranslations(io.BytesIO(blob))
            cat = Catalog(blob)
            self.assertEqual(cat.audit()["issues"], [])
            for method, args, key, form in [
                ("gettext", ("Colour",), b"Colour", 0),
                ("pgettext", ("menu", "Open"), b"menu\x04Open", 0),
                ("ngettext", ("file", "files", 2), b"file", 1),
            ]:
                result = cat.query(key)
                self.assertTrue(result["agree"])
                self.assertEqual(result["records"][0]["forms"][form], getattr(reference, method)(*args))

    def test_collision_and_physical_offsets(self):
        cat = Catalog(build())
        result = cat.query(b"Quit")
        self.assertEqual([p["slot"] for p in result["hash"]["path"]], [5, 0, 8])
        for item in result["hash"]["path"]:
            self.assertEqual(struct.unpack_from("<I", build(), item["offset"])[0], item["word"])
        self.assertEqual(gettext_hash(b"Quit"), 363524)
        self.assertEqual(result["binary"]["index"], 5)

    def test_missing_and_hashless(self):
        for slots in [(), SLOTS]:
            cat = Catalog(build(slots=slots))
            self.assertEqual(cat.query(b"invisible")["status"], "miss")
            self.assertEqual(cat.query(b"files")["status"], "miss")
            self.assertEqual(cat.query(b"")["status"], "hit")
            self.assertEqual(cat.query(b"")["selected_method"], "hash" if slots else "binary")

    def test_index_disagreements_and_cycles(self):
        changed = list(SLOTS)
        changed[5] = 0
        cat = Catalog(build(slots=changed))
        self.assertFalse(cat.query(b"Quit")["agree"])
        self.assertIn("hash-unreachable", {d["issue"] for d in cat.audit()["issues"]})
        cat = Catalog(build(slots=(1,) * 6))
        path = cat.query(b"absent")["hash"]
        self.assertEqual(path["status"], "cycle")
        self.assertEqual(len(path["path"]), path["period"])
        self.assertLessEqual(path["period"], 6)

    def test_invalid_pointer_and_order(self):
        cat = Catalog(build(entries=ENTRIES[::-1], slots=[99, 1, 1]))
        issues = {d["issue"] for d in cat.audit()["issues"]}
        self.assertTrue({"keys-not-strictly-sorted", "binary-unreachable", "duplicate-pointer",
                         "no-empty-slot", "invalid-slot"} <= issues)
        self.assertEqual(cat.query(b"")["hash"]["status"], "invalid-slot")

    def test_mime_charset_parameter_name_and_fold(self):
        for metadata in (b'Content-Type: text/plain; x-charset=ISO-8859-1; charset=UTF-8\n',
                         b'Content-Type: text/plain; x-charset="foo;charset=latin1";\r\n'
                         b' charset="UTF-8"\r\n'):
            entries = ((b'', metadata), ('café'.encode(), 'café'.encode()))
            cat = Catalog(build(entries=entries, slots=()))
            self.assertEqual(cat.charset.lower(), 'utf-8')
            self.assertEqual(cat.query('café'.encode(cat.charset))["records"][0]["forms"], ['café'])

    def test_layout_replay_and_valid_alternative(self):
        cat = Catalog(build())
        model = cat.layout()
        self.assertEqual(model["status"], "match")
        self.assertEqual(model["different_slots"], 0)
        self.assertEqual(model["worst_insertion"]["trail"],
                         [{"slot": 12, "existing_word": 2}, {"slot": 0, "existing_word": 1},
                          {"slot": 1, "existing_word": 0}])
        # Insert Colour before Close. Both can reach their records, despite different placement.
        alternative = list(SLOTS)
        alternative[1], alternative[12], alternative[9] = 0, 3, 2
        reordered = Catalog(build(slots=alternative))
        self.assertEqual(reordered.audit()["issues"], [])
        report = reordered.layout(limit=1)
        self.assertEqual((report["status"], report["different_slots"], len(report["examples"])),
                         ("different", 3, 1))
        self.assertEqual(Catalog(build(slots=())).layout()["status"], "unavailable")
        self.assertEqual(Catalog(build(slots=(1, 1, 1))).layout()["status"], "unreplayable")

    def test_format_errors(self):
        blob = build()
        for invalid in [b"", blob[:-1], blob[:28], blob[:4] + bytes.fromhex("01000000") + blob[8:],
                        blob[:28] + struct.pack("<2I", 0xffffffff, 28) + blob[36:],
                        blob[:-1] + b"X"]:
            with self.assertRaises(CatalogError):
                Catalog(invalid)
        with self.assertRaises(CatalogError):
            Catalog(blob).query(b"file\0files")


if __name__ == "__main__":
    unittest.main()
