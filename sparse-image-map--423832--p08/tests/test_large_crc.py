import random
import tempfile
import unittest
import zlib
from pathlib import Path

from repeated_crc import append_words
import sparsemap as sm
from test_sparsemap import CHECKED, cli, records


class ChecksumTests(unittest.TestCase):
    def test_seeded_oracle_over_threshold_and_odd_spans(self):
        rng = random.Random(803)
        counts = [0, 1, 16383, 16384, 16385, 32768, 65537]
        counts += [rng.randrange(50000, 120000) for _ in range(100)]
        for count in counts:
            word = rng.randbytes(4)
            prev = zlib.crc32(rng.randbytes(19))
            with self.subTest(count=count):
                self.assertEqual(append_words(prev, word, count), zlib.crc32(word * count, prev))

    def test_native_zlib_golden_values_for_four_tib(self):
        # Independently computed with libz crc32_combine64, including a prefix.
        for word, crc in [(b"word", 0x7777F14F), (bytes(4), 0xBEA95A70)]:
            self.assertEqual(append_words(zlib.crc32(b"prefix"), word, (1 << 40) + 3), crc)

    def test_terabyte_audit_real_entrypoint(self):
        blocks = (1 << 28) + 1
        header = sm.HEADER.pack(0xed26ff3a, 1, 0, 28, 12, 4096, blocks, 1, 0xb83e577f)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "terabyte.simg"
            path.write_bytes(header + sm.CHUNK.pack(0xcac3, 0, blocks, 12))
            result = cli("verify", path, "--require-full", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(records(result)[-1]["zero_view_crc32"], "b83e577f")
            report = records(cli("locate", path, 1 << 28, "--json"))
            self.assertEqual(report[0]["kind"], "DONT_CARE")

    def test_zero_checkpoint_and_prefix_contract(self):
        header = sm.HEADER.pack(0xed26ff3a, 1, 0, 28, 12, 4, 1, 2, 0)
        data = header + sm.CHUNK.pack(0xcac4, 0, 0, 16) + bytes(4)
        data += sm.CHUNK.pack(0xcac2, 0, 1, 16) + b"test"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefix.simg"
            path.write_bytes(data)
            result = cli("verify", path, "--require-full", "--json")
            self.assertEqual(result.returncode, 1)
            rows = records(result)
            self.assertEqual(rows[0]["status"], "match")
            self.assertEqual(rows[-1]["checksum_coverage"], "prefix")

    def test_middle_checkpoint_is_cumulative(self):
        data = bytearray(CHECKED.read_bytes())
        data[4164] ^= 1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad-prefix.simg"
            path.write_bytes(data)
            result = cli("verify", path, "--json")
            self.assertEqual(result.returncode, 1)
            rows = records(result)
            self.assertEqual([r["status"] for r in rows[:-1]], ["mismatch", "match", "match"])
            self.assertEqual(rows[0]["file_offset"], 4164)
