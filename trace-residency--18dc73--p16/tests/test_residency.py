import csv
import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import residency

REAL = ROOT / "samples/turnaround.vcd"
BOUND = ROOT / "samples/boundaries.vcd"


def run(path, *flags):
    output = io.StringIO()
    with redirect_stdout(output):
        residency.main([str(path), *map(str, flags)])
    return list(csv.DictReader(io.StringIO(output.getvalue())))


class ResidencyTests(unittest.TestCase):
    def test_all_real_windows_against_hdl_schedule(self):
        # Tick-by-tick bus oracle from the driver enables in turnaround.v.
        schedule = ["ZZZZ"] * 2 + ["0011"] * 3 + ["0XXX"] * 3 + ["0100"] * 2
        schedule += ["UUUU"] * 3 + ["ZZZZ"] * 2 + ["0011"] * 3
        for start in range(18):
            for end in range(start + 1, 19):
                rows = run(REAL, "--signal", "top.link", "--start", start, "--end", end)
                self.assertEqual(len(rows), 4)
                for offset, row in enumerate(rows):
                    self.assertEqual(row["signal"], f"top.link[{3-offset}]")
                    per_tick = [word[offset] for word in schedule[start:end]]
                    for state in "01XZU":
                        self.assertEqual(int(row[state+"_ticks"]), per_tick.count(state),
                                         (start, end, offset, state))

    def test_half_open_window(self):
        rows = run(BOUND, "--start", 3, "--end", 10)
        expected = {"chip.flag": (1, 4, 0, 1, 1), "chip.bus[2]": (2, 0, 2, 2, 1),
                    "chip.bus[1]": (2, 0, 2, 2, 1), "chip.bus[0]": (0, 4, 0, 2, 1),
                    "chip.late": (0, 1, 0, 0, 6)}
        self.assertEqual(len(rows), 5)
        for r in rows:
            counts = tuple(int(r[s+"_ticks"]) for s in "01XZU")
            self.assertEqual(counts, expected[r["signal"]])
            self.assertEqual(tuple(int(r[s+"_ps"]) for s in "01XZU"), tuple(n*10 for n in counts))
            self.assertEqual(sum(counts), 7)

    def test_grouping_and_alias_direction(self):
        rows = run(BOUND, "--signal", "chip.tap.pins", "--start", 3, "--end", 5, "--view", "spans")
        for i, r in enumerate(rows):
            self.assertEqual(r["signal"], f"chip.bus[{2-i}]")
            self.assertEqual(json.loads(r["aliases"]), [f"chip.tap.pins[{i}]"])
            self.assertEqual((r["source_tick"], r["source_line"]), ("0", "15"))
        rows = run(BOUND, "--signal", "chip.tap.mirrored", "--start", 4, "--end", 5, "--view", "activity")
        self.assertEqual([r["record_value"] for r in rows], ["X", "0", "1"])
        self.assertEqual({(r["before_tick"], r["after_tick"]) for r in rows}, {("1", "1")})

    def test_empty_reenable_and_uninitialized(self):
        rows = run(BOUND, "--signal", "chip.late", "--view", "spans")
        self.assertEqual([(r["state"],r["start_tick"],r["end_tick"],r["source_kind"])
                          for r in rows], [("U","0","6","uninitialized"), ("1","6","7","value"),
                                           ("U","7","11","dumpoff")])

    def test_errors_are_clean(self):
        for path, flags in [(REAL, ("--end","19")), (BOUND, ("--start","3","--end","3")),
                            (BOUND, ("--signal","missing"))]:
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                run(path, *flags)
            self.assertEqual(e.exception.code,2)
        for tail in ("#2\n", "1undeclared\n", "bu !\n", "$dumpoff\n", "bu \"\n"):
            with tempfile.TemporaryDirectory() as folder:
                p = Path(folder)/"invalid.vcd"
                p.write_text(BOUND.read_text() + tail)
                with self.subTest(tail=tail), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                    run(p)
                self.assertEqual(e.exception.code,2)


if __name__ == "__main__":
    unittest.main()
