import itertools
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from gaugepack import INT_MAX, INT_MIN, MAGIC, MODES, decode, encode, signed, unsigned


class GaugePackTests(unittest.TestCase):
    def test_exact_frames(self):
        values = [0, 63, 127, 254, 254]
        frames = {
            "delta": "47504b010105007e8001fe0100",
            "second": "47504b010205007e027efd01",
            "adaptive": "47504b01030502007e02027e0100",
            "packed": "47504b0104050201007e027e00",
        }
        for mode, hex_string in frames.items():
            data, sizes = encode(values, mode, 2)
            self.assertEqual(data, bytes.fromhex(hex_string))
            self.assertEqual(sizes.size, len(data))
            self.assertEqual(decode(bytes.fromhex(hex_string)), values)

    def test_varint_edges(self):
        for value, wire in [(-65, "8101"), (-64, "7f"), (63, "7e"), (64, "8001"),
                            (-8193, "818001"), (-8192, "ff7f"), (8191, "fe7f")]:
            self.assertEqual(signed(value), bytes.fromhex(wire))

    def test_roundtrips(self):
        rng = random.Random(742)
        cases = [[], [INT_MIN], [INT_MAX, INT_MIN], [INT_MIN, INT_MAX] * 10]
        cases += list(itertools.product([-64, 0, 63], repeat=4))
        for size in [7, 8, 9, 32, 33, 34, 35, 130, 405]:
            cases.append([rng.randint(INT_MIN, INT_MAX) for _ in range(size)])
        for values, mode, block in itertools.product(cases, MODES, (1, 8, 32, 128)):
            data, sizes = encode(values, mode, block)
            self.assertEqual(decode(data), list(values))
            self.assertEqual(len(data), sizes.size)

    def test_selector_alignment(self):
        for blocks in (0, 1, 7, 8, 9, 15, 16, 17):
            values = [128 * i for i in range(2 + 3 * blocks)]
            wire, sizes = encode(values, "packed", 3)
            self.assertEqual(sizes.selectors, (blocks + 7) // 8)
            self.assertEqual(decode(wire), values)
            if blocks % 8:
                invalid = bytearray(wire)
                invalid[sizes.header + sizes.selectors - 1] |= 0x80
                with self.assertRaisesRegex(ValueError, "unused selector bits"):
                    decode(invalid)

    def test_invalid_values(self):
        for values in ([True], [1.5], [INT_MIN - 1], [INT_MAX + 1]):
            with self.assertRaises(ValueError):
                encode(values)
        for block in (0, -1, True, INT_MAX + 1):
            with self.assertRaises(ValueError):
                encode([], block=block)
        with self.assertRaises(ValueError):
            encode([], "unknown")

    def test_malformed_frames(self):
        body = MAGIC + b"\x01"
        invalid = [b"", MAGIC, MAGIC + b"\x00\x00", body + b"\x80\x00",
                   body + b"\xff" * 12, body + b"\x01\x80",
                   body + b"\x00extra", MAGIC + b"\x03\x00\x00",
                   MAGIC + b"\x03\x03\x20\x00\x00\x04\x00",
                   body + b"\x01" + signed(INT_MAX + 1),
                   body + b"\x02" + signed(INT_MAX) + signed(1),
                   body + b"\x01" + unsigned(1 << 40)]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode(data)

    def test_truncation(self):
        for mode in MODES:
            data, _ = encode([INT_MAX, INT_MIN, 128, -64, 3000], mode, 2)
            for i in range(len(data)):
                with self.assertRaises(ValueError):
                    decode(data[:i])

    def test_observed_time_order(self):
        from experiment import read_observed
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "observed.csv"
            for times in ((20, 10, 10), (0, 0, 1), (-1, 0, 1)):
                path.write_text("elapsed_us,MemAvailable_kib,Dirty_kib\n" +
                                "".join(f"{t},300,15\n" for t in times))
                with self.assertRaisesRegex(ValueError, "strictly increasing"):
                    read_observed(path)
            path.write_text("elapsed_us,MemAvailable_kib,Dirty_kib\n0,300,15\n3,20,10\n9,30,11\n")
            self.assertEqual(read_observed(path)["Dirty_kib"], [15, 10, 11])

    def test_cli_respects_existing_output(self):
        script = Path(__file__).with_name("gaugepack.py")
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            source, packed, restored = [directory / n for n in ("source", "frame", "restored")]
            source.write_text("100\n200\n300\n")
            def invoke(*args):
                return subprocess.run([sys.executable, "-B", str(script), *args],
                                      capture_output=True)
            self.assertEqual(invoke("pack", source, packed).returncode, 0)
            self.assertEqual(invoke("unpack", packed, restored).returncode, 0)
            self.assertEqual(restored.read_bytes(), source.read_bytes())
            self.assertNotEqual(invoke("pack", source, restored).returncode, 0)
            self.assertEqual(restored.read_bytes(), source.read_bytes())


if __name__ == "__main__":
    unittest.main()
