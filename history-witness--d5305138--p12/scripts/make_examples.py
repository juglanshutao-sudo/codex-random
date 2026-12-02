"""Generate original, explicitly synthetic known-answer histories."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from history_witness.history import parse_records


def make(model, initial, ops):
    meta = {"type": "meta", "format": "history-witness/v1", "model": model,
            "initial": initial, "clock": "logical"}
    events = []
    for oid, start, end, fun, args, value, status in ops:
        events.append({"type": "invoke", "id": oid, "client": oid, "time": start,
                       "op": fun, "args": args})
        if end is not None:
            event = {"type": status, "id": oid, "client": oid, "time": end}
            if status == "ok":
                event["result"] = value
            events.append(event)
    events.sort(key=lambda e: e["time"])
    return parse_records([meta] + events)


def examples():
    yield "pending-observed", make("cas-register", 0, [
        ("uncertain-write", 0, 1, "write", {"value": 7}, None, "info"),
        ("observed", 2, 3, "read", {}, 7, "ok"),
        ("irrelevant-pending", 4, None, "write", {"value": 9}, None, "ok")])
    yield "overlap-register", make("cas-register", 0, [
        ("write-7", 0, 7, "write", {"value": 7}, None, "ok"),
        ("read-old", 1, 3, "read", {}, 0, "ok"),
        ("read-new", 2, 5, "read", {}, 7, "ok"),
        ("cas-false", 6, 8, "cas", {"expected": 0, "value": 8}, False, "ok")])
    yield "stale-read", make("cas-register", 0, [
        ("w", 0, 1, "write", {"value": 1}, None, "ok"),
        ("r", 2, 3, "read", {}, 0, "ok")])
    yield "double-cas", make("cas-register", 0, [
        ("cas-a", 0, 3, "cas", {"expected": 0, "value": 1}, True, "ok"),
        ("cas-b", 1, 2, "cas", {"expected": 0, "value": 2}, True, "ok")])
    yield "queue-duplicates-valid", make("queue", [], [
        ("enq-a", 0, 3, "enqueue", {"value": "same"}, None, "ok"),
        ("enq-b", 1, 4, "enqueue", {"value": "same"}, None, "ok"),
        ("deq-a", 5, 6, "dequeue", {}, {"empty": False, "value": "same"}, "ok"),
        ("deq-b", 7, 8, "dequeue", {}, {"empty": False, "value": "same"}, "ok"),
        ("deq-empty", 9, 10, "dequeue", {}, {"empty": True}, "ok")])
    yield "queue-double-dequeue", make("queue", ["ticket"], [
        ("take-a", 0, 3, "dequeue", {}, {"empty": False, "value": "ticket"}, "ok"),
        ("take-b", 1, 2, "dequeue", {}, {"empty": False, "value": "ticket"}, "ok")])
    yield "queue-impossible-empty", make("queue", [], [
        ("put", 0, 1, "enqueue", {"value": None}, None, "ok"),
        ("empty", 2, 3, "dequeue", {}, {"empty": True}, "ok")])
    yield "set-lost-update", make("set", [], [
        ("add-a", 0, 3, "add", {"value": "a"}, True, "ok"),
        ("add-b", 1, 2, "add", {"value": "b"}, True, "ok"),
        ("snapshot", 4, 5, "snapshot", {}, ["a"], "ok")])
    yield "set-valid", make("set", [], [
        ("a", 0, 4, "add", {"value": "x"}, True, "ok"),
        ("b", 1, 3, "add", {"value": "x"}, False, "ok"),
        ("c", 5, 6, "contains", {"value": "x"}, True, "ok"),
        ("d", 7, 8, "remove", {"value": "x"}, True, "ok")])
    yield "atomic-torn-read", make("keyed-register", {"a": 0, "b": 0}, [
        ("atomic-write", 0, 5, "write_many", {"values": {"a": 1, "b": 1}}, None, "ok"),
        ("torn-snapshot", 1, 4, "read_many", {"keys": ["a", "b"]}, {"a": 1, "b": 0}, "ok")])
    yield "independent-keys", make("keyed-register", {"a": 0, "b": 0}, [
        ("wa", 0, 4, "write", {"key": "a", "value": 1}, None, "ok"),
        ("wb", 1, 3, "write", {"key": "b", "value": 2}, None, "ok"),
        ("ra", 5, 6, "read", {"key": "a"}, 1, "ok"),
        ("rb", 7, 8, "read", {"key": "b"}, 2, "ok")])
    yield "known-no-effect", make("cas-register", 0, [
        ("failed", 0, 1, "write", {"value": 1}, None, "fail"),
        ("read", 2, 3, "read", {}, 0, "ok")])


if __name__ == "__main__":
    destination = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples")
    destination.mkdir(parents=True, exist_ok=True)
    for name, history in examples():
        history.write(destination / f"{name}.jsonl")
    print(f"generated {len(list(examples()))} original synthetic histories in {destination}")
