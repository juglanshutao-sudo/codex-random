import unittest
from ledger import METHODS, solve


class CallbackFailure(unittest.TestCase):
    def test_preserves_established_enclosure_and_failed_call(self):
        for method in METHODS:
            calls = []
            def callback(x):
                calls.append(x)
                if len(calls) == 3:
                    raise RuntimeError("instrument unavailable")
                return x - 0.4
            report = solve(callback, 0, 1, method=method)
            self.assertEqual(report["status"], "evaluation_error")
            self.assertEqual(report["calls"], 3)
            self.assertEqual(report["certificate"], report["trace"][1]["bracket"])
            self.assertEqual([r["x"] for r in report["trace"]], calls)
            self.assertEqual(report["trace"][-1]["error"], "instrument unavailable")
            self.assertEqual(report["trace"][-1]["error_type"], "RuntimeError")

    def test_user_interrupt_propagates(self):
        def cancelled(_):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            solve(cancelled, 0, 1)
