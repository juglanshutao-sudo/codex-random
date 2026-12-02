from copy import deepcopy
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import zlib

from window_courier.bundle import json_bytes, write_bundle
from window_courier.config import Config, CourierError
from window_courier.faults import ReplayError
from window_courier.reduction import reduce_witness
from window_courier.reduction_verify import verify_reduction
from window_courier.simulation import simulate
from window_courier.witness import (GuardedSelector, binding, edit_witness, execute,
    export_witness, observe, parse_witness, replay_original, signature, write_json_new)

ROOT = Path(__file__).resolve().parents[1]


def script_for(kind="data", noise=False):
    filename = "wrap-alias.json" if kind == "data" else "ack-alias.json"
    script = json.loads((ROOT / "examples" / filename).read_text())
    if noise:
        script["rules"] += [{"match": {"tx": tx}, "copies": [{"delay": 1}, {"delay": 101}],
                             "label": "irrelevant-expired-copy"} for tx in (2, 4, 6, 8)]
    return script


class ReducerSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def witness(self, kind="data", noise=False, **overrides):
        kwargs = dict(identity="seq-only", seq_bits=2, window=2, chunk_size=1,
                      delay_min=1, delay_max=1, timeout=50 if kind == "data" else 30)
        kwargs.update(overrides)
        config = Config(**kwargs)
        result = simulate(bytes(range(12)), config, script_for(kind, noise))
        folder = self.base / f"source-{len(list(self.base.iterdir()))}"
        write_bundle(folder, bytes(range(12)), result)
        spec, catalog = export_witness(folder)
        return spec, catalog, result

    def test_guarded_green_does_not_retarget_data_loss_to_ack(self):
        cfg = Config(seq_bits=2, window=1, chunk_size=1, timeout=10, delay_min=1, delay_max=1)
        script = {"schema": "window-courier-faults-v1", "rules": [
            {"match": {"tx": 1}, "copies": [{"delay": 1}, {"delay": 2}]},
            {"match": {"tx": 4}, "copies": []}]}
        original = simulate(b"ab", cfg, script)
        intended = original.decisions[3]
        self.assertEqual(intended["kind"], "DATA")
        # A narrowly scoped selector fixture tests the exact core uncertainty;
        # it does not claim a successful transfer is an exportable failure.
        model = SimpleNamespace(selection=lambda selected: selected,
            spec={"clean_copies": [{"delay": 1}]},
            records={(bytes.fromhex(intended["wire_hex"]), 1):
                     {"id": "loss", "decision": intended}})
        selector = GuardedSelector(model, ["loss"])
        edited = simulate(b"ab", cfg, selector=selector)
        actual = next(d for d in edited.decisions if not d["copies"])
        self.assertEqual(actual["tx"], 3)
        self.assertEqual(actual["wire_hex"], intended["wire_hex"])
        self.assertEqual(actual["kind"], "DATA")
        self.assertEqual(edited.recovered, b"ab")

    def test_export_exact_baseline_and_reduced_wire_replay(self):
        spec, catalog, original = self.witness(noise=True)
        self.assertEqual(len(catalog), 6)
        model = parse_witness(spec)
        guarded, record = execute(model)
        self.assertEqual(guarded.decisions, original.decisions)
        self.assertEqual(guarded.events, original.events)
        self.assertEqual(record["observation"]["outcome"], "target_failure")
        cert = reduce_witness(spec, self.base / "reduced", 100)
        self.assertEqual(cert["status"], "one_minimal")
        self.assertEqual(cert["best_selected"], ["d000001"])
        final, _ = execute(model, cert["best_selected"])
        replay = simulate(model.payload, model.config, replay=final.decisions)
        self.assertEqual(final.events, replay.events)
        self.assertEqual(final.recovered, bytes([0, 1, 2, 3, 0, 5, 6, 7, 8, 9, 10, 11]))
        self.assertTrue(verify_reduction(self.base / "reduced", 100)["one_minimal_verified"])

    def test_stale_ack_length_shortfall_is_kept_as_distinct_failure(self):
        spec, _, original = self.witness("ack", noise=True)
        # At t=5 payload 05 waits behind the missing 04. Payload 08, aliased
        # to seq 0, arrives at t=9 and flushes that already buffered 05 too.
        self.assertEqual(original.recovered, bytes([0, 1, 2, 3, 8, 5, 10, 11]))
        self.assertEqual(spec["target"]["failure_class"], "length_shortfall")
        cert = reduce_witness(spec, self.base / "ack-reduced", 100)
        self.assertEqual(cert["best_selected"], ["d000003", "d000009"])
        self.assertEqual(cert["status"], "one_minimal")
        self.assertTrue(verify_reduction(self.base / "ack-reduced", 100)["one_minimal_verified"])

    def test_same_generic_failure_or_same_class_is_insufficient(self):
        spec, _, first = self.witness()
        ack_spec, _, short = self.witness("ack")
        self.assertEqual(observe(bytes(range(12)), short, spec["target"])["outcome"], "different_failure")
        alternative = simulate(bytes(range(12)), first.config,
            {"schema": "window-courier-faults-v1", "rules": [
                {"match": {"tx": 2}, "copies": [{"delay": 1}, {"delay": 5}]}]})
        self.assertNotEqual(alternative.recovered, first.recovered)
        self.assertEqual(signature(bytes(range(12)), alternative.recovered)["failure_class"], "byte_substitution")
        self.assertEqual(observe(bytes(range(12)), alternative, spec["target"])["outcome"], "different_failure")
        self.assertNotEqual(ack_spec["target"]["recovered_sha256"], spec["target"]["recovered_sha256"])

    def test_zero_one_two_and_exact_sufficient_search_budgets(self):
        spec, _, _ = self.witness()
        for count in (0, 1, 2):
            with self.subTest(count=count):
                folder = self.base / f"budget-{count}"
                cert = reduce_witness(spec, folder, count)
                self.assertEqual(cert["status"], "unknown")
                self.assertEqual(cert["runs_used"], count)
                self.assertFalse(verify_reduction(folder, 100)["one_minimal_verified"])
        complete = reduce_witness(spec, self.base / "full", 100)
        exact = reduce_witness(spec, self.base / "exact", complete["runs_used"])
        self.assertEqual(exact["status"], "one_minimal")
        self.assertEqual(exact["best_selected"], complete["best_selected"])
        limited = verify_reduction(self.base / "full", complete["runs_used"] - 1)
        self.assertEqual(limited["status"], "unknown")
        self.assertFalse(limited["integrity_verified"])
        self.assertEqual(limited["reason"], "verification_run_budget")

    def test_simulation_budget_unknown_prevents_minimality_even_with_equal_bytes(self):
        spec, _, _ = self.witness("ack", max_time=50)
        model = parse_witness(spec)
        result, record = execute(model, ["d000009"])
        self.assertEqual(result.recovered, bytes(range(12)))
        self.assertEqual(record["observation"]["outcome"], "unknown")
        self.assertEqual(record["observation"]["reason"], "simulation_time_limit")
        cert = reduce_witness(spec, self.base / "unknown", 100)
        self.assertEqual(cert["status"], "unknown")
        self.assertEqual(cert["reason"], "unresolved_neighbor")
        checked = verify_reduction(self.base / "unknown", 100)
        self.assertTrue(checked["integrity_verified"])
        self.assertFalse(checked["one_minimal_verified"])

    def test_immutable_input_configuration_and_target_bindings(self):
        spec, _, _ = self.witness()
        for name in ("input", "config", "target"):
            modified = deepcopy(spec)
            if name == "input":
                modified["input_b64"] = "bm90LXNvdXJjZQ=="
            elif name == "config":
                modified["baseline"]["manifest"]["config"]["timeout"] += 1
            else:
                modified["target"]["failure_class"] = "length_shortfall"
            with self.subTest(name=name), self.assertRaises(CourierError):
                parse_witness(modified)
        edited = edit_witness(spec, disable=["d000009"])
        self.assertEqual(edited["binding_sha256"], spec["binding_sha256"])
        self.assertEqual(spec["selected"], ["d000001", "d000009"])

    def test_recomputed_hash_cannot_hide_modified_original_wire(self):
        spec, _, _ = self.witness()
        modified = deepcopy(spec)
        decision = modified["baseline"]["decisions"][0]
        raw = bytearray.fromhex(decision["wire_hex"])
        raw[12] ^= 1
        raw[-4:] = struct.pack("!I", zlib.crc32(raw[:-4]) & 0xffffffff)
        decision["wire_hex"] = raw.hex()
        modified["binding_sha256"] = binding(modified)
        with self.assertRaisesRegex(ReplayError, "wire_hex"):
            replay_original(parse_witness(modified))

    def test_certificate_and_saved_bundle_tamper_are_reexecuted(self):
        spec, _, _ = self.witness()
        folder = self.base / "tamper"
        cert = reduce_witness(spec, folder, 100)
        cert["evaluations"][1]["fingerprint"]["files"]["decisions.json"] = "0" * 64
        (folder / "certificate.json").write_bytes(json_bytes(cert))
        with self.assertRaisesRegex(ReplayError, "fresh wire execution"):
            verify_reduction(folder, 100)
        folder = self.base / "tamper-neighbors"
        cert = reduce_witness(spec, folder, 100)
        cert["neighbors"] = []
        (folder / "certificate.json").write_bytes(json_bytes(cert))
        with self.assertRaisesRegex(ReplayError, "coverage"):
            verify_reduction(folder, 100)

    def test_unknown_certificate_cannot_be_relabeled_minimal(self):
        spec, _, _ = self.witness("ack", max_time=50)
        folder = self.base / "forged"
        cert = reduce_witness(spec, folder, 100)
        cert["status"], cert["reason"] = "one_minimal", None
        (folder / "certificate.json").write_bytes(json_bytes(cert))
        with self.assertRaisesRegex(ReplayError, "unknown or failing neighbor"):
            verify_reduction(folder, 100)

    def test_passing_and_incomplete_runs_cannot_be_exported_as_failures(self):
        for label, cfg in (("pass", Config()), ("incomplete", Config(data_loss=1.0, max_time=5))):
            folder = self.base / label
            write_bundle(folder, b"abc", simulate(b"abc", cfg))
            with self.subTest(label=label), self.assertRaisesRegex(CourierError, "completed"):
                export_witness(folder)

    def test_edited_initial_selection_may_be_known_non_target(self):
        spec, _, _ = self.witness()
        edited = edit_witness(spec, disable=spec["selected"])
        cert = reduce_witness(edited, self.base / "passing-edit", 100)
        self.assertEqual(cert["status"], "not_target")
        self.assertIsNone(cert["best_selected"])
        self.assertEqual(verify_reduction(self.base / "passing-edit", 100)["status"], "not_target")

    def test_bad_ids_budget_collision_and_external_anchor(self):
        spec, _, _ = self.witness()
        for ids in (["missing"], ["d000001", "d000001"]):
            bad = deepcopy(spec)
            bad["selected"] = ids
            with self.assertRaises(CourierError):
                parse_witness(bad)
        for budget in (-1, True, 10001):
            with self.assertRaises(CourierError):
                reduce_witness(spec, self.base / "invalid", budget)
        output = self.base / "exists.json"
        write_json_new(output, spec)
        with self.assertRaises(CourierError):
            write_json_new(output, {})
        self.assertEqual(json.loads(output.read_text()), spec)
        reduce_witness(spec, self.base / "valid", 100)
        changed = edit_witness(spec, disable=["d000009"])
        write_json_new(self.base / "different.json", changed)
        with self.assertRaisesRegex(ReplayError, "anchor"):
            verify_reduction(self.base / "valid", 100, self.base / "different.json")


class WitnessCliTests(unittest.TestCase):
    def test_complete_separate_process_edit_save_reopen_replay_reduce_verify(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            base = Path(temp)
            (base / "source.bin").write_bytes(bytes(range(12)))
            def cli(expected, *args):
                proc = subprocess.run([sys.executable, "-m", "window_courier", *map(str, args), "--json"],
                                      cwd=ROOT, text=True, capture_output=True)
                self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
                return json.loads(proc.stdout)
            cli(3, "simulate", base / "source.bin", "-o", base / "original", "--identity", "seq-only",
                "--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1,
                "--timeout", 50, "--faults", ROOT / "examples/wrap-alias.json")
            exported = cli(0, "witness-export", base / "original", "-o", base / "original.json")
            edited = cli(0, "witness-edit", base / "original.json", "-o", base / "edited.json", "--disable", "d000009")
            self.assertEqual(edited["binding_sha256"], exported["binding_sha256"])
            run = cli(0, "witness-run", base / "edited.json", "-o", base / "edited-run")
            self.assertEqual(run["observation"]["outcome"], "target_failure")
            cli(3, "verify", base / "edited-run", "--source", base / "source.bin")
            replay = cli(3, "replay", base / "edited-run", "-o", base / "replayed")
            self.assertTrue(replay["replay_identical"])
            reduced = cli(0, "reduce", base / "edited.json", "-o", base / "reduced", "--max-runs", 100)
            self.assertEqual(reduced["best_selected"], ["d000001"])
            check = cli(0, "verify-reduction", base / "reduced", "--witness", base / "edited.json")
            self.assertTrue(check["one_minimal_verified"])
            cli(5, "verify-reduction", base / "reduced", "--max-runs", 1)
            cli(0, "inspect", base / "reduced/best", "--event", "deliver", "--limit", 5)
            cli(0, "render", base / "reduced/best", "-o", base / "best.svg")
            self.assertIn("<svg", (base / "best.svg").read_text())


if __name__ == "__main__":
    unittest.main()
