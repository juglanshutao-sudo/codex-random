"""Check V2 windows and actual inverse transitions, including a two-byte spill."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import report
from rans import LOW, pack


class WindowTests(unittest.TestCase):
    def test_boundaries(self):
        vector = (ROOT / "examples/bits.rns").read_bytes()
        for start, steps, actual, end, status in [
            (7, 3, 7, 10, "full"), (23, 3, 23, 24, "clipped"),
            (24, 1, 24, 24, "at_end"), (25, 1, 24, 24, "past_end"),
            (4, 0, 4, 4, "summary"), (24, 0, 24, 24, "summary"),
        ]:
            with self.subTest(start=start, steps=steps):
                result = report(vector, start, steps)
                self.assertEqual(result["window"], dict(requested_start=start, requested_steps=steps,
                                 start=actual, stop=end, returned=end-actual, status=status,
                                 direction="decode"))
                self.assertEqual([r["index"] for r in result["transitions"]], list(range(actual,end)))
        self.assertEqual(report(pack(b""), 0, 1)["window"]["status"], "at_end")

    def test_encode_order_and_arithmetic(self):
        # Very rare symbols exercise spilling two distinct bytes in one transition.
        source = (b"x" * 800 + b"abc") * 30
        frame = pack(source, 15)
        rows = report(frame, 0, len(source), "encode")["transitions"]
        pushes = bytearray()
        state = LOW
        two = False
        for i, row in enumerate(rows):
            self.assertEqual(row["index"], len(source)-1-i)
            self.assertEqual(row["state"], state)
            emitted = bytes.fromhex(row["emit"])
            for digit in emitted:
                self.assertEqual(state % 256, digit)
                state //= 256
            self.assertEqual(state, row["reduced"])
            two |= len(emitted) == 2 and emitted[0] != emitted[1]
            quotient, residue = divmod(state, row["freq"])
            state = quotient * (1 << 15) + residue + row["base"]
            self.assertEqual(state, row["next"])
            pushes.extend(emitted)
        self.assertTrue(two)
        self.assertEqual(state, int.from_bytes(frame[16:20], "little"))
        self.assertEqual(bytes(reversed(pushes)), frame[32:-8])
        short = report(frame, 801, 3, "encode")["transitions"]
        self.assertEqual([r["index"] for r in short], [803, 802, 801])


if __name__ == "__main__":
    unittest.main(verbosity=2)
