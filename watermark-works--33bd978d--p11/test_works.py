import copy
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from engine import Engine
from oracle import oracle
from works import load_snapshot

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples" / "turnstiles.jsonl"


def event(key, time, value=1):
    return dict(op="event", key=key, time=time, value=value)


def mark(t):
    return dict(op="watermark", time=t)


def feed(obj, rows):
    return [output for row in rows for output in obj.apply(row)]


def cmd(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "works.py"), *map(str, args)],
                          capture_output=True)


class WindowSemantics(unittest.TestCase):
    def test_known_boundary_and_tie_order(self):
        rows = [event("z", -1, 20), event("a", -3, -2), event("a", 0), mark(0),
                mark(0), event("a", -10, 0), event("new", -1, -1), mark(2),
                event("z", -5), mark(3), event("z", -5), mark(1000)]
        obj = Engine(10, 3)
        out = feed(obj, rows)
        self.assertEqual(out, oracle(rows, 10, 3))
        self.assertEqual([(o["at"], o["key"], o.get("revision"), o.get("total")) for o in out],
                         [(4, "a", 1, -2), (4, "z", 1, 20), (6, "a", 2, -2),
                          (7, "new", 1, -1), (9, "z", 2, 21), (11, "z", None, None),
                          (12, "a", 1, 1)])
        self.assertEqual(out[-2], dict(at=11, kind="late", key="z", start=-10, end=0,
                                      watermark=3, event_time=-5, value=1))
        self.assertEqual(obj.state()["windows"], [])

    def test_zero_grace_leap_fires_once_and_evicts(self):
        obj = Engine(1, 0)
        out = feed(obj, [event("x", 2), event("x", 0), mark(3), mark(3), event("x", 2)])
        self.assertEqual([o["kind"] for o in out], ["pane", "pane", "late"])
        self.assertEqual([o["start"] for o in out], [0, 2, 2])
        self.assertFalse(obj.buckets)

    def test_invalid_record_leaves_state_unchanged(self):
        obj = Engine(4, 1)
        feed(obj, [mark(0), event("k", 1)])
        before = obj.state()
        for row in [mark(-1), event("", 0), event("k", 0, True), event("k", .5),
                    {"op": "event"}, [], dict(op="watermark", time=0, extra=1)]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                obj.apply(row)
            self.assertEqual(before, obj.state())
        for args in [(True, 0), (0, 1), (1, -1)]:
            with self.assertRaises(ValueError):
                Engine(*args)

    def test_random_traces_every_cut_against_offline_oracle(self):
        for seed in range(48):
            rng = random.Random(seed)
            width = rng.randrange(1, 11)
            grace = rng.randrange(0, 11)
            wm = -10
            rows = []
            for _ in range(45):
                if rng.random() < .28:
                    wm += rng.randrange(0, 9)
                    rows.append(mark(wm))
                else:
                    rows.append(event(rng.choice(["a", "b", "闸", "Ω"]),
                                      wm + rng.randrange(-20, 21), rng.randrange(-20, 21)))
            expected = oracle(rows, width, grace)
            full = Engine(width, grace)
            self.assertEqual(feed(full, rows), expected, seed)
            prefix = Engine(width, grace)
            emitted = []
            for cut in range(len(rows) + 1):
                restored = Engine.restore(json.loads(json.dumps(prefix.state())))
                self.assertEqual(emitted + feed(restored, rows[cut:]), expected, (seed, cut))
                self.assertEqual(restored.state(), full.state(), (seed, cut))
                if cut < len(rows):
                    emitted.extend(prefix.apply(rows[cut]))

    def test_snapshot_structure(self):
        obj = Engine()
        feed(obj, [event("x", 1), mark(10)])
        for changes in [dict(revision=0), dict(count=0), dict(start=2), dict(key="")]:
            data = copy.deepcopy(obj.state())
            data["windows"][0].update(changes)
            with self.assertRaises(ValueError):
                Engine.restore(data)


class JournalRecovery(unittest.TestCase):
    def test_cli_every_cut_is_byte_identical(self):
        expected = (ROOT / "evidence" / "v0-oracle.jsonl").read_bytes()
        rows = SAMPLE.read_bytes().splitlines()
        with tempfile.TemporaryDirectory() as d:
            snap = Path(d) / "state.json"
            for cut in range(len(rows) + 1):
                a = cmd(SAMPLE, "--through", cut, "--save", snap)
                b = cmd(SAMPLE, "--resume", snap, "--save", snap)
                self.assertEqual((a.returncode, b.returncode), (0, 0), (a.stderr, b.stderr))
                self.assertEqual(a.stdout + b.stdout, expected, cut)
                self.assertEqual(load_snapshot(snap)[0].offset, len(rows))

    def test_successful_resume_after_append_and_failed_resumes(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log"
            snap = Path(d) / "checkpoint"
            lines = SAMPLE.read_bytes().splitlines(keepends=True)
            log.write_bytes(b"".join(lines[:5]))
            a = cmd(log, "--save", snap)
            original = snap.read_bytes()
            log.write_bytes(b"".join(lines))
            b = cmd(log, "--resume", snap)
            self.assertEqual(a.stdout + b.stdout, cmd(log).stdout)
            self.assertEqual((a.returncode, b.returncode), (0, 0))
            for content, message in [(b"", b"ends before"), (b" "+b"".join(lines), b"prefix differs"),
                                     (b"".join(lines[:5])+b'{"op":"bad"}\n', b"record 6")]:
                log.write_bytes(content)
                failed = cmd(log, "--resume", snap, "--save", snap)
                self.assertEqual(failed.returncode, 2)
                self.assertIn(message, failed.stderr)
                self.assertEqual(snap.read_bytes(), original)
            snap.write_bytes(original.replace(b'"total": 9', b'"total": 8'))
            self.assertIn(b"damaged snapshot", cmd(log, "--resume", snap).stderr)

    def test_both_cli_reject_same_wire_errors(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log"
            for bad in ['{"op":"event","time":0,"key":"x","value":true}',
                        '{"op":"watermark","time":0,"time":2}',
                        '{"op":"watermark","time":1,"extra":true}',
                        '{"op":"event","time":0,"key":"","value":1}']:
                log.write_text(bad + "\n", encoding="utf-8")
                other = subprocess.run([sys.executable, "-B", str(ROOT / "oracle.py"), str(log)],
                                       capture_output=True)
                self.assertEqual((cmd(log).returncode, other.returncode), (2, 2), bad)

    def test_bundle_retry_never_publishes_a_failed_chunk(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log"
            first, second = Path(d) / "first", Path(d) / "second"
            first_two = [event("x", 0, 3), mark(10)]
            def write_log(rows):
                log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            write_log(first_two + [mark(9)])
            self.assertEqual(cmd(log, "--bundle", first, "--through", 0).returncode, 0)
            failed = cmd(log, "--resume", first / "state.json", "--bundle", second)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(failed.stdout, b"")
            self.assertFalse(second.exists())
            write_log(first_two + [mark(15), event("x", 0)])
            ok = cmd(log, "--resume", first / "state.json", "--bundle", second)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(ok.stdout, b"")
            self.assertEqual((second / "output.jsonl").read_bytes(), cmd(log).stdout)
            self.assertEqual(load_snapshot(second / "state.json")[0].offset, 4)
            self.assertEqual(cmd(log, "--bundle", second).returncode, 2)

    def test_refuse_malformed_input_and_path_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log"
            snap = Path(d) / "snap"
            for raw in [b"\n", b'{"op":"watermark","time":1,"time":2}\n', b"\xff\n"]:
                log.write_bytes(raw)
                result = cmd(log, "--save", snap)
                self.assertEqual(result.returncode, 2)
                self.assertIn(b"record 1", result.stderr)
                self.assertFalse(snap.exists())
            log.write_bytes(SAMPLE.read_bytes())
            self.assertIn(b"destination is the journal", cmd(log, "--save", log).stderr)
            self.assertEqual(log.read_bytes(), SAMPLE.read_bytes())
            self.assertIn(b"before --through", cmd(log, "--through", 20, "--save", snap).stderr)
            self.assertFalse(snap.exists())


if __name__ == "__main__":
    unittest.main()
