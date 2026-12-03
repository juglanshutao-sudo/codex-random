import json
import unittest
from pathlib import Path

from loom import Code, LAYOUTS, burst_mask, erase, replay, group_certificates
from study import modulo_prediction


def in_span(target, basis):
    while target:
        pivot = target.bit_length()
        if pivot not in basis:
            break
        target ^= basis[pivot]
    return target == 0


def observable_ids(rows, erased, n):
    # A source coordinate is determined by retained wire equations iff its
    # unit vector lies in their GF(2) row span. No group-recovery rule here.
    basis = {}
    for i, r in enumerate(rows):
        if i in erased:
            continue
        while r:
            pivot = r.bit_length()
            if pivot not in basis:
                basis[pivot] = r
                break
            r ^= basis[pivot]
    return {i for i in range(n) if in_span(1 << i, basis)}


class Recovery(unittest.TestCase):
    def test_equation_oracle_all_masks(self):
        source = bytes((0, 90, 255, 0, 17, 200))
        n = len(source)
        for layout in LAYOUTS:
            code = Code.build(3, 2, layout)
            frame = code.encode(source)
            impulses = [code.encode(bytes(int(j == k) for j in range(n))) for k in range(n)]
            equations = [sum(int(b) << k for k, b in enumerate(column)) for column in zip(*impulses)]
            for bits in range(1 << len(frame)):
                mask = {i for i in range(len(frame)) if bits & (1 << i)}
                values, restored = code.decode(erase(frame, mask))
                expected = observable_ids(equations, mask, n)
                self.assertEqual([source[i] if i in expected else None for i in range(n)], values)
                self.assertEqual(set(restored), {i for i in expected if code.inverse[i] in mask})

    def test_observable_certificates_exhaustively(self):
        source = b"ABCDEF"
        for layout in LAYOUTS:
            code = Code.build(2, 3, layout)
            sent = code.encode(source)
            for bits in range(1 << len(sent)):
                mask = [slot for slot in range(len(sent)) if bits & (1 << slot)]
                observed = erase(sent, mask)
                decoded, _ = code.decode(observed)
                certs = group_certificates(code, observed)
                self.assertEqual([i for cert in certs for i in cert["undetermined_source_ids"]],
                                 [i for i, value in enumerate(decoded) if value is None])
                for cert in certs:
                    for vector in cert["toggle_basis"]:
                        alternative = bytearray(source)
                        for idx in vector:
                            alternative[idx] ^= 1
                        self.assertNotEqual(alternative, source)
                        self.assertEqual(erase(code.encode(alternative), mask), observed)

    def test_same_codewords_by_permutation(self):
        source = bytes(range(12))
        for layout in LAYOUTS:
            code = Code.build(4, 3, layout)
            self.assertEqual(sorted(code.order), list(range(12)))
            self.assertEqual(code.encode(source)[12:], bytes((3, 2, 9, 8)))

    def test_parity_and_zero_are_distinct(self):
        config = json.loads(Path("examples/parity-loss.json").read_text())
        for data in replay(config)["layouts"].values():
            self.assertEqual(data["unknown_source_ids"], [0])
            self.assertIsNone(data["decoded_source_bytes"][0])
        config["erased_slots"] = [0]
        for data in replay(config)["layouts"].values():
            self.assertEqual(data["decoded_source_bytes"][0], 0)

    def test_rfc_like_single_burst_and_formula(self):
        for width in range(1,7):
            code = Code.build(6, 3, "round_robin")
            data = bytes(range(18))
            for a in range(19-width):
                actual, _ = code.decode(erase(code.encode(data), range(a, a+width)))
                self.assertEqual(list(data), actual)
        for l,r,d in ((1,4,6),(5,2,8),(3,5,4),(6,6,6)):
            for a in range(19-d-r):
                obs = erase(code.encode(data), burst_mask(a,d,l,r,18))
                self.assertEqual(code.decode(obs)[0].count(None), modulo_prediction(6,l,r,d))

    def test_stream_boundary_and_period(self):
        from stream import run
        from tempfile import TemporaryDirectory
        import csv
        with TemporaryDirectory() as scratch:
            def count(distance):
                run(3, 3, 2, distance, scratch)
                with (Path(scratch)/"stream-phases.csv").open() as file:
                    return [(r["layout"], r["phase"], r["unknown"]) for r in csv.DictReader(file)]
            self.assertEqual(count(15), count(27))
            # Align each burst with slot zero in successive 12-slot blocks.
            rr = [r for r in count(12) if r[:2] == ("round_robin", "0")]
            self.assertEqual(rr[0][-1], "0")
            # For these within-block starts recover the V1 byte experiment exactly.
            for layout, phase, unknown in count(3):
                if int(phase) + 3 + 2 <= 12:
                    code = Code.build(3, 3, layout)
                    mask = burst_mask(int(phase), 3, 2, 2, 12)
                    values, _ = code.decode(erase(code.encode(bytes(range(9))), mask))
                    self.assertEqual(values.count(None), int(unknown))

    def test_input_errors(self):
        cfg = json.loads(Path("examples/resonance.json").read_text())
        for key,value in (("groups",False),("groups",0),("source_hex","0g"),("source_hex","ff")):
            with self.assertRaises(ValueError):
                replay(dict(cfg, **{key:value}))
        for key,value in (("scope","ring"),("start",True),("distance",1),("first",0),("start",17)):
            with self.assertRaises(ValueError):
                replay(dict(cfg, bursts=dict(cfg["bursts"], **{key:value})))
        del cfg["bursts"]
        for slots in ([30], [-1], [0, 0], [True], 7):
            with self.assertRaises(ValueError):
                replay(dict(cfg, erased_slots=slots))


if __name__ == "__main__":
    unittest.main()
