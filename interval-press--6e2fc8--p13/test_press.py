"""Run from this directory with python3 -B -m unittest -v."""
import contextlib
from fractions import Fraction
import io
from itertools import product
import json
from pathlib import Path
import random
import tempfile
import unittest
from zlib import crc32

from coder import Model, decode, encode
import press


def exact_leaf(sequence, entries, precision, *, with_frame=False):
    """Locate the whole finite-precision leaf in *original* [0,1) coordinates.

    No bit reader/writer or pending-output state. A grid spacing represents
    fixed register precision. Fit a half-width window around a leaf after
    each cut, retaining the same global endpoints throughout magnification.
    """
    left, right = Fraction(0), Fraction(1)
    window, span = left, right
    total = sum(weight for _, weight in entries)
    for byte in sequence:
        tick = span / (2 ** precision)
        ticks = (right - left) / tick
        assert ticks.denominator == 1
        weight_before = 0
        for symbol, weight in entries:
            if byte == symbol:
                break
            weight_before += weight
        right = left + tick * (ticks.numerator * (weight_before + weight) // total)
        left += tick * (ticks.numerator * weight_before // total)
        while True:
            offsets = (window, window + span / 2, window + span / 4)
            matches = [x for x in offsets if x <= left and right <= x + span / 2]
            if not matches:
                break
            window, span = matches[0], span / 2
    if with_frame:
        return left, right, window, span
    return left, right


def reseal(blob):
    return bytes(blob[:-4]) + press.TRAILER.pack(crc32(blob[:-4]))


class Arithmetic(unittest.TestCase):
    def test_prefix_cylinder_contained_in_leaf(self):
        for precision in [5, 8, 16]:
            entries = [(65, 2), (66, 3), (67, 1)]
            model = Model(entries)
            for length in range(6):
                for sequence in product(b"ABC", repeat=length):
                    sequence = bytes(sequence)
                    payload, count = encode(sequence, model, precision)
                    prefix = int.from_bytes(payload, "big") >> (-count % 8)
                    lo, hi = exact_leaf(sequence, entries, precision)
                    self.assertLessEqual(lo, Fraction(prefix, 2**count))
                    self.assertLessEqual(Fraction(prefix + 1, 2**count), hi)
                    self.assertEqual(decode(payload, count, length, model, precision), sequence)

    def test_every_tag_against_partition(self):
        entries = [(12, 1), (25, 3), (31, 2)]
        model = Model(entries)
        leaves = []
        for seq in product(model.symbols, repeat=4):
            lo, hi = exact_leaf(seq, entries, 5)
            leaves.append((lo, hi, bytes(seq)))
        leaves.sort()
        self.assertEqual(leaves[0][0], 0)
        self.assertEqual(leaves[-1][1], 1)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(leaves, leaves[1:])))
        for tag in range(256):
            point = Fraction(tag, 256)
            expect = next(seq for lo, hi, seq in leaves if lo <= point < hi)
            self.assertEqual(decode(bytes([tag]), 8, 4, model, 5), expect)

    def test_decoder_trace_tags_against_original_coordinate(self):
        entries = [(0, 2), (1, 3), (2, 1)]
        model = Model(entries)
        for sequence in product(range(3), repeat=4):
            message = bytes(sequence)
            payload, bits = encode(message, model, 5)
            tag_point = Fraction(int.from_bytes(payload, "big"), 1 << (8 * len(payload)))
            rows = []
            decode(payload, bits, 4, model, 5, rows.append)
            for i, row in enumerate(rows[1:-1], start=1):
                left, right, origin, span = exact_leaf(message[:i], entries, 5, with_frame=True)
                tick = span / 32
                scaled = (tag_point - origin) / tick
                self.assertEqual(row["exit"]["tag"], scaled.numerator // scaled.denominator)
                self.assertEqual(row["exit"]["interval"],
                                 [int((left - origin) / tick), int((right - origin) / tick) - 1])
                self.assertEqual(row["byte"], sequence[i - 1])
                self.assertTrue(row["cumulative"][0] <= row["rank"] < row["cumulative"][1])
                for step in row["steps"]:
                    idx = step["read"]["index"]
                    if idx < bits:
                        expected = (payload[idx // 8] >> (7 - idx % 8)) & 1
                        self.assertEqual(step["read"], dict(index=idx, bit=expected, source="payload"))
                    else:
                        self.assertEqual(step["read"], dict(index=idx, bit=0, source="virtual_zero"))

    def test_long_middle_underflow(self):
        model = Model([(0, 1), (1, 2), (2, 1)])
        rows = []
        msg = bytes([1]) * 300 + bytes([0, 2])
        payload, bits = encode(msg, model, trace=rows.append)
        self.assertEqual(rows[299]['steps'][-1]['pending'], 300)
        self.assertEqual(decode(payload, bits, len(msg), model), msg)


class Container(unittest.TestCase):
    def test_real_boundaries(self):
        rng = random.Random(5381)
        for data in [b"", b"z", bytes(range(256)), bytes(range(256)) * 65,
                     b"z" * press.MAX_TOTAL + bytes(range(255)),
                     rng.randbytes(32768), b"z" * press.MAX_RAW]:
            archive = press.parse(press.pack(data))
            self.assertEqual(archive.recover(), data)
            self.assertEqual(archive.model.total, min(len(data), press.MAX_TOTAL))
        with self.assertRaises(press.FormatError):
            press.pack(b"q" * (press.MAX_RAW + 1))

    def test_all_single_bit_errors_and_truncations(self):
        original = press.pack(b"BACABACABA")
        for i in range(len(original) * 8):
            changed = bytearray(original)
            changed[i // 8] ^= 1 << (i % 8)
            with self.assertRaises(press.FormatError):
                press.parse(changed)
        for cut in range(len(original)):
            with self.assertRaises(press.FormatError):
                press.parse(original[:cut])
        with self.assertRaises(press.FormatError):
            press.parse(original + b"x")

    def test_corrupt_but_rechecksummed_frames(self):
        good = press.pack(b"BACABACABA")
        for index, new_value in [(4, 7), (5, 255), (9, 255), (14, 0),
                                 (19, 66), (21, 0), (21, 4), (15, 0)]:
            changed = bytearray(good)
            changed[index] = new_value
            with self.assertRaises(press.FormatError):
                press.parse(reseal(changed)).recover()
        empty = bytearray(press.pack(b""))
        for last in [0x41, 0x80]:
            empty[-5] = last
            with self.assertRaises(press.FormatError):
                press.parse(reseal(empty)).recover()

    def test_atomic_workflow_and_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            raw, packed, saved, trace = [Path(directory) / name for name in "abcd"]
            raw.write_bytes(b"BACABACABA")
            self.assertEqual(press.main(["pack", str(raw), str(packed)]), 0)
            self.assertEqual(press.main(["unpack", str(packed), str(saved)]), 0)
            self.assertEqual(saved.read_bytes(), raw.read_bytes())
            self.assertEqual(press.main(["trace", str(packed), str(trace)]), 0)
            records = list(map(json.loads, trace.read_text().splitlines()))
            ranges = []
            bit_string = ""
            for row in records[1:]:
                for step in row.get("steps", [row]):
                    begin, end = step["bit_range"]
                    self.assertEqual(begin, len(bit_string))
                    if begin < end:
                        emit = step['emit']
                        bit_string += str(emit['first']) + str(1 - emit['first']) * emit['opposite_copies']
                    self.assertEqual(end, len(bit_string))
                    ranges.append(step.get('rule'))
            self.assertTrue({'E1', 'E2', 'E3'} <= set(ranges))
            self.assertEqual(bit_string, format(int.from_bytes(press.parse(packed.read_bytes()).payload, "big"), "016b"))
            packed.write_bytes(packed.read_bytes()[:-1])
            saved.write_bytes(b"preserve me")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(press.main(["unpack", str(packed), str(saved)]), 2)
            self.assertEqual(saved.read_bytes(), b"preserve me")
            self.assertFalse(list(Path(directory).glob(".interval-*")))

    def test_window_begins_with_deferred_bits(self):
        archive = press.parse(press.pack(b"BACABACABA"))
        def records(start, count):
            out = io.BytesIO()
            press.write_trace(out, archive, archive.recover(), start, count)
            return [json.loads(line) for line in out.getvalue().splitlines()]
        complete = records(0, 10)
        middle = records(4, 1)
        self.assertEqual(middle[0]["window"], [4, 5])
        self.assertEqual(middle[1], {"kind":"skip", "symbols":[0,4]})
        self.assertEqual(middle[2], complete[5])
        self.assertEqual(middle[2]["entry"], complete[4]["exit"])
        self.assertEqual(middle[2]["entry"]["pending"], 3)
        self.assertEqual(middle[3], {"kind":"skip", "symbols":[5,10]})
        self.assertEqual(len(middle), 4)
        tail = records(10, 0)
        self.assertEqual(tail[-1], complete[-1])
        self.assertEqual([row["kind"] for row in records(4, 0)], ["model","skip","skip"])

    def test_decoder_window(self):
        data = b"BACABACABA" * 9
        archive = press.parse(press.pack(data))
        def records(side, start, count):
            out = io.BytesIO()
            press.write_trace(out, archive, data, start, count, side)
            return [json.loads(line) for line in out.getvalue().splitlines()]
        full = records("decoder", 0, len(data))
        middle = records("decoder", 10, 15)
        self.assertEqual(middle[1], full[1])
        self.assertEqual(middle[2]["symbols"], [0, 10])
        self.assertEqual(middle[3:-1], full[12:27])
        self.assertEqual(middle[-1], {"kind":"skip", "symbols":[25,len(data)]})
        enc = records("encoder", 0, len(data))
        for a, b in zip(enc[1:-1], full[2:-1]):
            self.assertEqual((a["byte"], a["narrowed"]), (b["byte"], b["narrowed"]))
            self.assertEqual([i["rule"] for i in a["steps"]], [i["rule"] for i in b["steps"]])
            self.assertEqual(a["exit"]["interval"], b["exit"]["interval"])
        reads = [step["read"] for row in full[2:-1] for step in row["steps"]]
        self.assertEqual({"payload","virtual_zero"}, {r["source"] for r in reads})
        self.assertEqual(full[-1]["state"]["payload_bits_read"], archive.bits)
        self.assertEqual(full[-1]["stop_reason"], "declared_length")

    def test_fixture_identity(self):
        directory = Path(__file__).parent / "examples"
        self.assertEqual(press.pack((directory / "ticket.raw").read_bytes()),
                         (directory / "ticket.ipr").read_bytes())
        with (directory / "ticket.ipr").open("rb") as file:
            archive = press.parse(file.read())
        destination = io.BytesIO()
        press.write_trace(destination, archive, archive.recover(), 0, 32)
        self.assertEqual(destination.getvalue(), (directory / "ticket.jsonl").read_bytes())
        destination = io.BytesIO()
        press.write_trace(destination, archive, archive.recover(), 0, 32, "decoder")
        self.assertEqual(destination.getvalue(), (directory / "ticket-decoder.jsonl").read_bytes())


if __name__ == '__main__':
    unittest.main()
