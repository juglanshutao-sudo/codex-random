"""Bound frame checks include wire vectors independent of tree construction."""
import unittest
from pathlib import Path

from packets import Codebook, PacketError, decode, encode, read_json, replay
from test_packets import book_for


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.book = book_for([3, 1], 2)
        self.msg = list("ABBAAAB")
        self.bare = bytes.fromhex("00000007b3")

    def test_hand_vector_and_accounting(self):
        self.assertEqual(encode(self.book, self.msg), self.bare)
        wire = encode(self.book, self.msg, bound=True)
        self.assertEqual(wire.hex(), "b1a763a44b2719058100000007b3")
        self.assertEqual(decode(self.book, self.bare)[0], self.msg)
        self.assertEqual(decode(self.book, wire, bound=True)[0], self.msg)
        report = replay(self.book, wire, bound=True)
        self.assertEqual(report["format"], "bound-v1")
        self.assertEqual(report["tunstall"]["frame_bits"], 112)
        self.assertEqual(report["fixed_symbol_baseline"]["frame_bits"], 112)
        self.assertEqual(report["phrases"][0]["frame_bits"], [104, 106])
        self.assertEqual(report["phrases"][-1]["frame_bits"], [110, 112])
        for row in (report["tunstall"], report["fixed_symbol_baseline"]):
            self.assertEqual(row["frame_bits"], sum(row[key] for key in (
                "header_bits", "format_bits", "model_tag_bits", "alignment_bits", "payload_bits")))
        self.assertEqual(encode(self.book, [], bound=True)[-4:], bytes(4))
        self.assertIsNone(replay(self.book, encode(self.book, [], bound=True),
                                 bound=True)["tunstall"]["frame_bits_per_symbol"])

    def test_model_identity_and_order(self):
        wire = encode(self.book, self.msg, bound=True)
        self.assertEqual(decode(book_for([12, 4], 2), wire, bound=True)[0], self.msg)
        renamed = book_for([3, 1], 2, ["B", "A"])
        self.assertEqual(decode(renamed, self.bare)[0], list("BAABBBA"))
        for other in (renamed, book_for([1, 3], 2), book_for([3, 1], 3), book_for([4, 1], 2)):
            with self.assertRaisesRegex(PacketError, "model tag mismatch"):
                decode(other, wire, bound=True)
        unicode_book = book_for([3, 1], 2, ["温", "升"])
        unicode_wire = encode(unicode_book, ["温", "升"], bound=True)
        self.assertEqual(decode(unicode_book, unicode_wire, bound=True)[0], ["温", "升"])

    def test_boundary_failures(self):
        wire = encode(self.book, self.msg, bound=True)
        for stop in range(len(wire)):
            with self.subTest(stop=stop), self.assertRaisesRegex(PacketError, "truncated"):
                decode(self.book, wire[:stop], bound=True)
        with self.assertRaisesRegex(PacketError, "unsupported bound format"):
            decode(self.book, self.bare, bound=True)
        with self.assertRaisesRegex(PacketError, "truncated phrase"):
            decode(self.book, wire)
        with self.assertRaisesRegex(PacketError, "extra payload"):
            decode(self.book, wire + bytes(1), bound=True)
        damaged = bytes([wire[0], wire[1] ^ 128]) + wire[2:]
        with self.assertRaisesRegex(PacketError, "model tag mismatch"):
            decode(self.book, damaged, bound=True)

    def test_bundled_relay(self):
        root = Path("examples")
        book = Codebook(read_json(root / "relay-model.json"))
        bare = (root / "relay-window.pp").read_bytes()
        bound = (root / "relay-window.bound.pp").read_bytes()
        self.assertEqual(bound[9:], bare)
        self.assertEqual(decode(book, bound, bound=True)[0], read_json(root / "relay-window.json"))
