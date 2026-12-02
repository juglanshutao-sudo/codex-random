"""Reproduce the interior HALT bug and exercise reverse event navigation."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import unittest

from unspool import Machine, Fault, assemble, dispatch, session


class NavigatorTests(unittest.TestCase):
    def test_interior_halt_does_not_advertise_unreachable_instruction(self):
        vm = Machine(assemble("PUSH 1\nJZ alternative\nHALT\nalternative: PUSH 0\nHALT"), ())
        with redirect_stdout(io.StringIO()) as stream:
            session(vm, iter(["run", "state", "back", "replay"]))
        rows = [json.loads(s) for s in stream.getvalue().splitlines()]
        for row in (rows[0], rows[1], rows[3]):
            self.assertTrue(row["state"]["halted"])
            self.assertNotIn("next", row)
        self.assertEqual(rows[2]["next"]["source"], "HALT")

    def test_seek_write_and_io_without_losing_recorded_future(self):
        source = (Path(__file__).parent / "examples/register.us").read_text()
        vm = Machine(assemble(source), [20, -7])
        dispatch(vm, "run")
        final = vm.state()
        self.assertEqual(dispatch(vm, "rewind emit")["matched"]["step"], 8)
        self.assertEqual(vm.state()["output"], [])
        self.assertEqual(dispatch(vm, "rewind store balance")["matched"]["step"], 7)
        self.assertEqual(vm.state()["memory"], {"balance": 20})
        stop = vm.position
        for invalid in ("rewind store missing", "rewind store", "rewind emit unexpected"):
            with self.assertRaises(Fault):
                dispatch(vm, invalid)
            self.assertEqual(vm.position, stop)
        self.assertEqual(dispatch(vm, "rewind read")["matched"]["step"], 3)
        self.assertEqual(vm.state()["cursor"], 1)
        dispatch(vm, "rewind store balance")
        self.assertEqual(vm.state()["memory"], {})
        dispatch(vm, "run")
        self.assertEqual(vm.state(), final)
        self.assertEqual(len(vm.history), 9)
