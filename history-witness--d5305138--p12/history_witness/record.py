"""Real threaded workloads and a reusable one-process monotonic recorder."""
import threading
from time import monotonic_ns
from .history import parse_records, snapshot_json, HistoryError


class KnownNoEffect(Exception):
    """Raise only when the adapter guarantees the operation had no effect."""


class Recorder:
    def __init__(self, model, initial):
        self.lock = threading.Lock()
        self._events = [snapshot_json({"type": "meta", "format": "history-witness/v1", "model": model,
                        "initial": initial, "clock": "monotonic_ns"})]
        self.next_id = 0
        self.epoch = monotonic_ns()

    def _event(self, kind, oid, client, **fields):
        with self.lock:
            event = snapshot_json({"type": kind, "id": oid, "client": client,
                                   "time": monotonic_ns() - self.epoch, **fields})
            self._events.append(event)

    @property
    def events(self):
        """A detached event-list view; mutation cannot edit recorder storage."""
        with self.lock:
            return snapshot_json(self._events)

    def call(self, client, name, args, function):
        with self.lock:
            oid = f"op{self.next_id}"
            self.next_id += 1
        self._event("invoke", oid, client, op=name, args=args)
        try:
            value = function()
        except KnownNoEffect as exc:
            self._event("fail", oid, client, reason=str(exc))
            raise
        except Exception as exc:
            # Generic exception does NOT prove absence of side effects.
            self._event("info", oid, client, reason=f"{type(exc).__name__}: {exc}")
            raise
        try:
            self._event("ok", oid, client, result=value)
        except HistoryError:
            # The function already ran. An unrecordable result cannot prove that
            # the operation had no effect, so retain it as explicitly uncertain.
            self._event("info", oid, client, reason="response was not valid JSON data")
            raise
        return value

    def history(self):
        # Copy under the same lock that appends events. Parsing after detachment
        # avoids holding the capture lock while validating the entire prefix.
        with self.lock:
            records = snapshot_json(self._events)
        return parse_records(records)


def record_demo(kind="cas", implementation="locked"):
    if kind not in ("cas", "queue", "set") or implementation not in ("locked", "racy"):
        raise ValueError("choose cas/queue/set and locked/racy")
    model, initial = {"cas": ("cas-register", 0), "queue": ("queue", ["ticket"]),
                      "set": ("set", [])}[kind]
    recorder = Recorder(model, initial)
    state = {"value": initial.copy() if isinstance(initial, list) else initial}
    mutex, ready, mid = threading.Lock(), threading.Barrier(2), threading.Barrier(2)
    errors = []

    def operation(number):
        if kind == "cas":
            observed = state["value"]
            if implementation == "racy":
                mid.wait(timeout=5)
            if observed == 0:
                state["value"] = number
                return True
            return False
        if kind == "queue":
            observed = state["value"][0] if state["value"] else None
            if implementation == "racy":
                mid.wait(timeout=5)
            if observed is None:
                return {"empty": True}
            if state["value"]:
                state["value"].pop(0)
            return {"empty": False, "value": observed}
        old = state["value"].copy()
        if implementation == "racy":
            mid.wait(timeout=5)
        state["value"] = sorted(old + [number])
        return True

    def worker(number):
        try:
            ready.wait(timeout=5)
            def invoke():
                if implementation == "locked":
                    with mutex:
                        return operation(number)
                return operation(number)
            name, args = {"cas": ("cas", {"expected": 0, "value": number}),
                          "queue": ("dequeue", {}), "set": ("add", {"value": number})}[kind]
            recorder.call(f"worker{number}", name, args, invoke)
        except Exception as exc:
            errors.append(exc)
    threads = [threading.Thread(target=worker, args=(number,)) for number in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    if any(t.is_alive() for t in threads) or errors:
        raise RuntimeError(f"recording workload failed: {errors}")
    if kind == "set":
        recorder.call("observer", "snapshot", {}, lambda: state["value"].copy())
    return recorder.history()
