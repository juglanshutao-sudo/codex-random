import unittest
from history_witness.history import parse_records
from history_witness.search import check


def history(model, initial, operations):
    records = [{"type": "meta", "format": "history-witness/v1", "model": model,
                "initial": initial, "clock": "logical"}]
    events = []
    for oid, start, end, op, args, result in operations:
        events.append((start, {"type": "invoke", "id": oid, "client": oid, "time": start,
                               "op": op, "args": args}))
        if end is not None:
            events.append((end, {"type": "ok", "id": oid, "client": oid, "time": end,
                                 "result": result}))
    records += [e for _, e in sorted(events, key=lambda x: x[0])]
    return parse_records(records)


class CoreProbe(unittest.TestCase):
    def test_pending_write_observed(self):
        h = history("cas-register", 0, [("w", 0, None, "write", {"value": 1}, None),
            ("r", 1, 2, "read", {}, 1)])
        result = check(h)
        self.assertEqual("linearizable", result["status"])
        self.assertEqual(["w", "r"], [s["id"] for s in result["witness"]["order"]])

    def test_unused_pending_can_be_deleted(self):
        h = history("cas-register", 0, [("r", 0, 1, "read", {}, 0),
            ("w", 2, None, "write", {"value": 8}, None)])
        self.assertEqual("linearizable", check(h)["status"])

    def test_stale_read(self):
        h = history("cas-register", 0, [("w", 0, 1, "write", {"value": 1}, None),
            ("r", 2, 3, "read", {}, 0)])
        self.assertEqual("nonlinearizable", check(h)["status"])

    def test_double_success_cas(self):
        h = history("cas-register", 0, [("a", 0, 3, "cas", {"expected": 0, "value": 1}, True),
            ("b", 1, 2, "cas", {"expected": 0, "value": 2}, True)])
        self.assertEqual("nonlinearizable", check(h)["status"])

    def test_equal_times_follow_event_order(self):
        h = history("cas-register", 0, [("w", 0, 1, "write", {"value": 1}, None),
            ("r", 1, 2, "read", {}, 0)])
        self.assertEqual("nonlinearizable", check(h)["status"])

    def test_atomic_snapshot_not_key_partitioned(self):
        h = history("keyed-register", {"a": 0, "b": 0}, [
            ("w", 0, 3, "write_many", {"values": {"a": 1, "b": 1}}, None),
            ("r", 1, 2, "read_many", {"keys": ["a", "b"]}, {"a": 1, "b": 0})])
        self.assertEqual("nonlinearizable", check(h)["status"])

if __name__ == "__main__":
    unittest.main()
