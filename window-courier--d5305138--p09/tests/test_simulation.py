import copy
import json
from pathlib import Path
import unittest
from window_courier.config import Config, CourierError
from window_courier.faults import ReplayError
from window_courier.oracle import check
from window_courier.simulation import simulate
from window_courier.wire import Packet, decode, encode

ROOT = Path(__file__).resolve().parents[1]


def rules(*items):
    return {"schema": "window-courier-faults-v1", "rules": list(items)}


class EndToEndTests(unittest.TestCase):
    def assert_exact(self, payload, result):
        verdict = check(payload, result.recovered, result.events, result.stats)
        self.assertTrue(verdict["ok"], verdict)
        self.assertEqual(result.recovered, payload)
        self.assertLessEqual(result.stats["max_receiver_buffer"], result.config.window)

    def test_empty_single_binary_and_many_wraps(self):
        for payload in (b"", b"\x00", bytes(range(256)) * 3 + b"\xff"):
            with self.subTest(size=len(payload)):
                result = simulate(payload, Config(seq_bits=2, window=2, chunk_size=7))
                self.assert_exact(payload, result)
                if len(payload) > 100:
                    self.assertGreater(result.stats["sequence_wraps"], 20)

    def test_mixed_faults_recover_and_exercise_all_faults(self):
        script = json.loads((ROOT / "examples/mixed-faults.json").read_text())
        payload = bytes(range(256)) * 2 + b"!"
        result = simulate(payload, Config(seq_bits=2, window=2, chunk_size=16), script)
        self.assert_exact(payload, result)
        for name in ("losses", "duplicate_copies", "invalid_packets", "expired_copies", "timeouts", "out_of_order", "ignored_acks"):
            self.assertGreater(result.stats[name], 0, name)

    def test_lost_final_ack_requires_duplicate_fin_ack(self):
        cfg = Config(seq_bits=2, window=2, chunk_size=3, delay_max=1)
        result = simulate(b"abc", cfg, rules({"match": {"kind": "ACK", "seq": 1, "nth": 1}, "copies": []}))
        self.assert_exact(b"abc", result)
        self.assertEqual(result.stats["fin_transmissions"], 2)
        self.assertEqual(result.stats["completion_tick"], 27)
        self.assertEqual(result.stats["receiver_complete_tick"], 1)

    def test_ack_arrival_at_rto_precedes_timeout(self):
        result = simulate(b"x", Config(window=1, chunk_size=1, delay_max=1, timeout=2))
        self.assert_exact(b"x", result)
        self.assertEqual(result.stats["retransmissions"], 0)
        self.assertEqual(result.stats["completion_tick"], 4)

    def test_channel_quiescence_excludes_obsolete_timer_deadlines(self):
        result = simulate(b"x", Config(window=1, chunk_size=1, delay_max=1, timeout=25))
        self.assert_exact(b"x", result)
        self.assertEqual(result.stats["completion_tick"], 4)
        self.assertEqual(result.stats["quiescence_tick"], 4)
        self.assertGreater(result.stats["last_tick"], 4)

    def test_lifetime_boundary_is_inclusive(self):
        cfg = Config(seq_bits=2, window=2, chunk_size=1, lifetime=6, delay_max=1, timeout=20)
        for delay in (6, 7):
            result = simulate(b"abcde", cfg, rules({"match": {"tx": 1}, "copies": [{"delay": 1}, {"delay": delay}]}))
            self.assert_exact(b"abcde", result)
            copies = [e for e in result.events if e.get("tx") == 1 and e.get("copy") == 1]
            expected = "arrival" if delay == 6 else "packet_expire"
            self.assertEqual([(e["event"], e["at"]) for e in copies], [(expected, 6)])

    def test_modulo_only_counterexample_and_explicit_epoch_fix(self):
        script = json.loads((ROOT / "examples/wrap-alias.json").read_text())
        payload = bytes(range(12))
        for identity in ("seq-only", "epoch"):
            cfg = Config(seq_bits=2, window=2, chunk_size=1, delay_max=1, timeout=50, identity=identity)
            result = simulate(payload, cfg, script)
            verdict = check(payload, result.recovered, result.events, result.stats)
            if identity == "seq-only":
                self.assertFalse(verdict["ok"])
                self.assertEqual(verdict["first_mismatch"], 4)
                self.assertEqual(result.recovered[4], 0)
                self.assertTrue(result.stats["protocol_complete"])
            else:
                self.assert_exact(payload, result)
                self.assertGreater(result.stats["rejected_data"], 0)

    def test_old_ack_alias_is_visible_to_oracle(self):
        script = rules({"match": {"tx": 3}, "copies": [{"delay": 1}, {"delay": 5}]},
                       {"match": {"tx": 9}, "copies": []})
        payload = bytes(range(12))
        for identity in ("seq-only", "epoch"):
            cfg = Config(seq_bits=2, window=2, chunk_size=1, delay_max=1, timeout=30, identity=identity, max_time=500)
            result = simulate(payload, cfg, script)
            if identity == "epoch":
                self.assert_exact(payload, result)
            else:
                self.assertFalse(check(payload, result.recovered, result.events, result.stats)["ok"])

    def test_exhausted_epoch_refuses_before_sending(self):
        cfg = Config(seq_bits=1, epoch_bits=1, window=1, chunk_size=1)
        self.assert_exact(b"abc", simulate(b"abc", cfg))
        with self.assertRaisesRegex(CourierError, "epoch capacity exhausted"):
            simulate(b"abcd", cfg)

    def test_all_loss_stops_at_time_bound_with_honest_failure(self):
        result = simulate(b"lost", Config(data_loss=1, max_time=13, timeout=5))
        self.assertFalse(result.stats["protocol_complete"])
        self.assertEqual(result.stats["termination"], "time_limit")
        self.assertFalse(check(b"lost", result.recovered, result.events, result.stats)["ok"])
        self.assertEqual(result.recovered, b"")

    def test_event_bound_is_independent_of_time_bound(self):
        result = simulate(b"abc", Config(data_loss=1, max_events=2))
        self.assertEqual(result.stats["processed_events"], 2)
        self.assertEqual(result.stats["termination"], "event_limit")

    def test_seed_reproducibility_and_exact_replay(self):
        cfg = Config(seq_bits=2, window=2, chunk_size=5, seed=713, data_loss=.3, ack_loss=.3, duplicate=.4, corrupt=.05, timeout=9)
        payload = bytes(range(137))
        first = simulate(payload, cfg)
        self.assert_exact(payload, first)
        for other in (simulate(payload, cfg), simulate(payload, cfg, replay=first.decisions)):
            self.assertEqual(first.events, other.events)
            self.assertEqual(first.decisions, other.decisions)
            self.assertEqual(first.stats, other.stats)

    def test_replay_missing_extra_modified_or_wrong_type_rejected(self):
        cfg = Config()
        first = simulate(b"test", cfg)
        modified = copy.deepcopy(first.decisions)
        modified[0]["wire_hex"] = "00"
        wrong_type = copy.deepcopy(first.decisions)
        wrong_type[0]["tx"] = True
        for trace in (first.decisions[:-1], first.decisions + [first.decisions[-1]], modified, wrong_type):
            with self.assertRaises(ReplayError):
                simulate(b"test", cfg, replay=trace)

    def test_oracle_detects_output_and_event_mutations(self):
        payload = b"independent ground truth"
        result = simulate(payload, Config())
        self.assertFalse(check(payload, result.recovered + b"x", result.events, result.stats)["ok"])
        rows = copy.deepcopy(result.events)
        next(e for e in rows if e["event"] == "deliver")["offset"] = 1
        self.assertFalse(check(payload, result.recovered, rows, result.stats)["ok"])
        rows = [e for e in result.events if e["event"] != "deliver"]
        self.assertFalse(check(payload, result.recovered, rows, result.stats)["ok"])


class WireAndValidationTests(unittest.TestCase):
    def test_wire_roundtrip_and_no_absolute_number(self):
        packet = Packet("DATA", 7, 3, b"\x00\xff")
        raw = encode(packet)
        self.assertEqual(raw.hex()[:24], "574301010000000700030002")
        self.assertEqual(len(raw), 18)
        self.assertEqual(decode(raw), packet)
        with self.assertRaisesRegex(CourierError, "CRC32"):
            decode(raw[:-1] + bytes([raw[-1] ^ 1]))

    def test_invalid_config_and_rules_fail_clearly(self):
        for kwargs in ({"seq_bits": 2, "window": 3}, {"data_loss": float("nan")}, {"timeout": 0}, {"chunk_size": True}, {"delay_min": 4, "delay_max": 2}):
            with self.subTest(kwargs=kwargs), self.assertRaises(CourierError):
                Config(**kwargs)
        for script in ({}, rules({"match": {"absolute_index": 1}, "copies": []}), rules({"match": {}, "copies": [{"delay": 0}]})):
            with self.assertRaises(CourierError):
                simulate(b"x", Config(), script)


if __name__ == "__main__":
    unittest.main()
