"""Regress the independently reproduced P12-SYS-001 capture boundary defect."""
import copy
import threading
import unittest
from history_witness.record import Recorder
from history_witness.search import check
from history_witness.history import HistoryError


class RecorderSnapshots(unittest.TestCase):
    def test_completed_request_reuse_cannot_change_history_or_verdict(self):
        recorder = Recorder("cas-register", 0)
        actual, request = [0], {"value": 1}
        def write():
            actual[0] = request["value"]
        recorder.call("writer", "write", request, write)
        recorder.call("reader", "read", {}, lambda: actual[0])
        captured = recorder.history()
        before = captured.digest
        self.assertEqual("linearizable", check(captured)["status"])
        request["value"] = 2
        self.assertEqual(1, actual[0])
        self.assertEqual(1, captured.records[1]["args"]["value"])
        self.assertEqual(before, captured.digest)
        self.assertEqual(before, recorder.history().digest)
        self.assertEqual("linearizable", check(captured)["status"])

    def test_nested_initial_and_result_are_frozen(self):
        initial = {"data": [{"items": [1, {"flag": True}]}]}
        expected = copy.deepcopy(initial)
        recorder = Recorder("cas-register", initial)
        initial["data"][0]["items"][1]["flag"] = False
        response = copy.deepcopy(expected)
        returned = recorder.call("reader", "read", {}, lambda: response)
        self.assertIs(response, returned)
        response["data"][0]["items"].append(99)
        h = recorder.history()
        self.assertEqual(expected, h.meta["initial"])
        self.assertEqual(expected, h.records[-1]["result"])
        self.assertEqual("linearizable", check(h)["status"])

    def test_invocation_is_captured_before_function_reuses_nested_request(self):
        request = {"value": {"nested": [1]}}
        recorder = Recorder("cas-register", None)
        def implementation():
            captured = recorder.history()
            self.assertEqual("pending", captured.operations[0].status)
            request["value"]["nested"].append(2)
        recorder.call("writer", "write", request, implementation)
        self.assertEqual({"nested": [1]}, recorder.history().operations[0].args["value"])

    def test_returned_histories_and_event_views_are_detached(self):
        recorder = Recorder("cas-register", {"value": [0]})
        recorder.call("reader", "read", {}, lambda: {"value": [0]})
        first, second = recorder.history(), recorder.history()
        digest = second.digest
        first.meta["initial"]["value"].append(1)
        first.records[-1]["result"]["value"].append(2)
        events = recorder.events
        events[0]["initial"]["value"].append(3)
        self.assertEqual(digest, second.digest)
        self.assertEqual(digest, recorder.history().digest)
        recorder.call("later", "read", {}, lambda: {"value": [0]})
        self.assertEqual(digest, second.digest)
        self.assertEqual(1, len(second.operations))
        self.assertEqual(2, len(recorder.history().operations))

    def test_concurrent_prefixes_are_well_formed_and_stable(self):
        recorder = Recorder("cas-register", {"payload": [0]})
        barrier = threading.Barrier(5)
        stop = threading.Event()
        failures, snapshots = [], []
        def worker(number):
            try:
                barrier.wait(timeout=5)
                for _ in range(12):
                    response = {"payload": [0]}
                    recorder.call(f"worker{number}", "read", {}, lambda: response)
                    response["payload"].append(number)
            except Exception as exc:
                failures.append(exc)
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
        for thread in threads:
            thread.start()
        barrier.wait(timeout=5)
        while any(thread.is_alive() for thread in threads):
            captured = recorder.history()
            snapshots.append((captured, captured.digest, len(captured.operations)))
        for thread in threads:
            thread.join(timeout=5)
        self.assertFalse(failures)
        final = recorder.history()
        self.assertEqual(48, len(final.operations))
        self.assertEqual("linearizable", check(final)["status"])
        times = [e["time"] for e in final.records[1:]]
        self.assertEqual(times, sorted(times))
        for captured, digest, count in snapshots:
            self.assertEqual(digest, captured.digest)
            self.assertEqual(count, len(captured.operations))
            self.assertEqual("linearizable", check(captured)["status"])

    def test_non_json_capture_cannot_fabricate_no_effect(self):
        with self.assertRaises(HistoryError):
            Recorder("cas-register", {"bad": {1, 2}})
        recorder = Recorder("cas-register", 0)
        with self.assertRaises(HistoryError):
            recorder.call("r", "read", {}, lambda: {1, 2})
        self.assertTrue(recorder.history().operations[0].pending)
        self.assertNotEqual("fail", recorder.history().operations[0].status)


if __name__ == "__main__":
    unittest.main()
