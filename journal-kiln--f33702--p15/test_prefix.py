import tempfile
import unittest
from pathlib import Path
import kiln


class PrefixTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "inventory"
        kiln.append(self.path, [["set", "a", "b"]])
        self.base = self.path.read_bytes()

    def denied(self, suffix):
        damaged = self.base + suffix
        self.path.write_bytes(damaged)
        result = kiln.inspect(self.path)
        self.assertEqual(result.status, "corrupt", (suffix, result))
        self.assertEqual(result.valid_end, len(self.base))
        self.assertEqual(result.state, {"a": "b"})
        for mutate in (kiln.repair, kiln.compact, lambda p: kiln.append(p, [["del","a"]])):
            with self.assertRaises(ValueError):
                mutate(self.path)
            self.assertEqual(self.path.read_bytes(), damaged)

    def test_impossible_lengths_in_short_header(self):
        for n in (0, 1, 12, (1 << 20) + 1):
            header = kiln.HEADER.pack(b"JKT1", 2, n, 0)
            for end in (16, 17, 18, 19):
                self.denied(header[:end])

    def test_impossible_incomplete_payloads(self):
        reference = kiln.frame(2, kiln.encode([["set", "a", "x"*12]]))
        header = reference[:24]
        for bad in (b'[!', b'[[]', b'[["SET', b'[["del",""', b'[["set","a","\\q',
                    b'[["del","\\u000a', b'[["del","\xed\xa0', b'[["del","a"]]',
                    b'[["set","a","\xc0'):
            self.denied(header + bad)
        # Grammar is valid so far but two missing bytes cannot close this set.
        n = 15
        self.denied(kiln.frame(2, b"x" * n)[:24] + b'[["set","abc"')
        # A complete del operation needs exactly one closing bracket here,
        # or a comma and another entire operation. Two available bytes is impossible.
        self.denied(kiln.frame(2, b"x" * 14)[:24] + b'[["del","a"]')

    def test_all_prefixes_of_canonical_escape_and_utf8_variants(self):
        ops = [["set", 'a"\\', ''.join(chr(i) for i in range(128)) + "é温😀"],
               ["del", "𐀀"], ["set", "x", ""]]
        suffix = kiln.frame(2, kiln.encode(ops))
        for i in range(1, len(suffix)):
            self.path.write_bytes(self.base + suffix[:i])
            self.assertEqual(kiln.inspect(self.path).status, "torn_tail", i)

    def test_impossible_crc_with_short_syntactically_plausible_suffix(self):
        for missing in (1, 2, 3, 4):
            # The CRC uniquely specifies the last <=4 bytes. Its sole candidate
            # still must extend this syntax, even if the prefix alone is valid.
            payload = kiln.encode([["set", "a", "copper"]])
            bad = payload[:-missing] + b"!" * missing
            self.denied(kiln.frame(2, bad)[:-kiln.FOOTER.size - missing])

    def test_crc_suffix_roundtrip_against_zlib(self):
        import random
        import zlib
        from prefix import crc_suffix

        rng = random.Random(1701)
        for size in (1, 2, 3, 4):
            for _ in range(256):
                known = rng.randbytes(rng.randrange(64))
                missing = rng.randbytes(size)
                self.assertEqual(crc_suffix(known, size, zlib.crc32(known + missing)), missing)
        base = b"independent"
        available = {zlib.crc32(base + bytes([i])) for i in range(256)}
        absent = next(i for i in range(257) if i not in available)
        self.assertIsNone(crc_suffix(base, 1, absent))
