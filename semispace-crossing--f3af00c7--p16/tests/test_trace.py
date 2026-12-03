import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from audit import AuditError, audit_report
from crossing import replay
from semispace import Forward, Heap, Ref

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class TraceTest(unittest.TestCase):
    def report(self, filename, capacity):
        source = (EXAMPLES / (filename + ".heap")).read_text()
        # Offline verification is also available for an ordinary, unverified export.
        document = replay(source, capacity, keep_going=True)
        return source, json.loads(json.dumps(document))

    def test_reopen_json_without_trusting_verified_flag(self):
        for filename, capacity, gcs in [("crossing", 20, 2), ("transit", 6, 1), ("recovery", 6, 2)]:
            with self.subTest(filename=filename):
                p, d = self.report(filename, capacity)
                self.assertFalse(d["verified"])
                stats = audit_report(p, d, capacity, keep_going=True)
                self.assertEqual(stats["collections"], gcs)
                self.assertGreaterEqual(stats["events"], gcs)

    def test_tampered_moves_and_all_event_kinds(self):
        source, report = self.report("crossing", 20)
        for kind, key, wrong in [
                ("start", "free", 21), ("copy", "source", "root x"), ("copy", "words", 300),
                ("copy", "new", 0), ("reuse", "new", 20), ("scanned", "scan", 19),
                ("scanned", "object", 19), ("reuse", "source", "@99.0")]:
            with self.subTest(kind=kind, key=key):
                d = copy.deepcopy(report)
                gc = next(row["collections"][0] for row in d["steps"] if row["collections"])
                e = next(e for e in gc["events"] if e["kind"] == kind and e[key] != wrong)
                e[key] = wrong
                with self.assertRaisesRegex(AuditError, rf"events.*{key}"):
                    audit_report(source, d, 20)
        for location in ["moves", "events"]:
            d = copy.deepcopy(report)
            gc = next(row["collections"][0] for row in d["steps"] if row["collections"])
            gc[location].pop()
            with self.assertRaisesRegex(AuditError, location):
                audit_report(source, d, 20)
        d = copy.deepcopy(report)
        g = next(r["collections"][0] for r in d["steps"] if r["collections"])
        g["moves"][0]["old"] += 1
        with self.assertRaisesRegex(AuditError, "moves.*old"):
            audit_report(source, d)

    def test_tampered_temporary_root_and_failed_allocation(self):
        source, report = self.report("transit", 6)
        gc = report["steps"][3]["collections"][0]
        gc["events"][1]["source"] = "root only"
        with self.assertRaisesRegex(AuditError, "argument 0"):
            audit_report(source, report, 6, True)
        source, report = self.report("recovery", 6)
        report["steps"][1]["roots"]["pin"] = "@0"
        with self.assertRaisesRegex(AuditError, "roots.pin"):
            audit_report(source, report, 6, True)

    def test_tampered_flip_wrong_active_and_generation(self):
        source, report = self.report("identity", 20)
        for wrong in ["@2", "@20", "@23", 22]:
            with self.subTest(wrong=wrong):
                d = copy.deepcopy(report)
                d["steps"][-1]["result"] = wrong
                with self.assertRaisesRegex(AuditError, r"line 5.result"):
                    audit_report(source, d)
        source, report = self.report("crossing", 20)
        gc = [r["collections"][0] for r in report["steps"] if r["collections"]][-1]
        gc["old_base"] = 0
        with self.assertRaisesRegex(AuditError, "old_base"):
            audit_report(source, report)

    def test_damaged_forwarding_header_despite_truthful_event(self):
        collect = Heap.collect

        def corrupt(heap, *args, **kwargs):
            result = collect(heap, *args, **kwargs)
            moved = heap.collections[-1]["moves"][0]
            heap.arena[moved["old"]] = Forward(Ref(moved["new"] + 1))
            return result

        with patch.object(Heap, "collect", corrupt):
            with self.assertRaisesRegex(AuditError, "wrong forwarding header"):
                replay("alloc a 0\ngc", 6, verify=True)

    def test_report_bound_to_original_program_and_capacity(self):
        src, doc = self.report("identity", 20)
        with self.assertRaisesRegex(AuditError, "capacity"):
            audit_report(src, doc, 21)
        with self.assertRaisesRegex(AuditError, "instruction"):
            audit_report(src.replace("alloc b 1", "alloc b 2"), doc)
        doc["steps"].pop()
        with self.assertRaisesRegex(AuditError, "missing step"):
            audit_report(src, doc)
