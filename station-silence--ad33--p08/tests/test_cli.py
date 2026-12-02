import csv
from datetime import date
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from overlap import overlap

HAND = sorted((ROOT / "examples/hand").glob("*.dly"))
REAL = sorted((ROOT / "examples/noaa").glob("*.dly"))
A, B, C = [p.stem for p in HAND]


def csv_rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def json_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


class CliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scratch = Path(tmp.name)
        self.out = self.scratch / "report"

    def command(self, files, *extra, start="2023-12-29", end="2024-01-03", success=True):
        args = [sys.executable, "-B", str(ROOT / "station_silence.py"), *map(str, files),
                "--element", "PRCP", "--start", start, "--end", end, "--out", str(self.out), *map(str, extra)]
        result = subprocess.run(args, cwd=self.scratch, text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return result

    def test_hand_threshold_event_and_evidence(self):
        self.command(HAND, "--coverage", ROOT / "examples/hand/coverage.csv", "--min-days", 3)
        event, = json_rows(self.out / "events.jsonl")
        self.assertEqual((event["start"], event["end"], event["days"], event["duration_kind"]),
                         ("2023-12-31", "2024-01-02", 3, "exact"))
        self.assertEqual([s["members"] for s in event["segments"]], [[A,B], [A,B,C], [A,B]])
        gaps = csv_rows(self.out / "station_gaps.csv")
        self.assertEqual([(g["station"],g["days"],g["left_censored"],g["right_censored"]) for g in gaps],
                         [(A,"5","1","0"), (B,"4","0","1"), (C,"1","0","0")])
        pieces = json_rows(self.out / "gap_evidence.jsonl")
        self.assertEqual({p["gap_id"] for p in pieces},{gid for s in event["segments"] for gid in s["gap_ids"]})
        flagged, = [p for p in pieces if p["reason"] == "quality_flag"]
        self.assertEqual((flagged["start"],flagged["source"],flagged["line"],flagged["qflag"]),
                         ("2024-01-01","D3",2,"X"))

    def test_keep_flag_merges_member_segments(self):
        self.command(HAND, "--assume-window", "--quality", "keep")
        event, = json_rows(self.out / "events.jsonl")
        segment, = event["segments"]
        self.assertEqual((segment["days"],segment["members"]), (3,[A,B]))
        summary = csv_rows(self.out / "station_summary.csv")[-1]
        self.assertEqual((summary["valid_days"],summary["flagged_value_days"]), ("6","1"))

    def test_minimum_days_filters_events_only(self):
        self.command(HAND, "--assume-window","--min-days",4)
        self.assertEqual(json_rows(self.out/"events.jsonl"),[])
        self.assertEqual(len(csv_rows(self.out/"station_gaps.csv")),3)

    def test_real_three_stations_agree_with_independent_oracle(self):
        self.command(REAL, "--coverage",ROOT/"examples/noaa/coverage.csv","--element","TMAX",
                     start="2023-12-01",end="2024-02-29")
        oracle = json.loads((ROOT/"evidence/v0/probe.json").read_text())["noaa"]
        summaries = csv_rows(self.out/"station_summary.csv")
        self.assertEqual(len(summaries),6)
        for row in summaries:
            expected = oracle[row["station"]]["per_element"][row["element"]]
            self.assertEqual(int(row["valid_zero_days"]), expected["zero"])
            self.assertEqual(int(row["valid_days"]), expected["days"])
            self.assertEqual(int(row["gap_days"]), 0)
        self.assertEqual(json_rows(self.out/"events.jsonl"), [])
        self.assertEqual(csv_rows(self.out/"unknown_coverage.csv"), [])

    def test_no_coverage_never_infers_missing_from_raw_rows(self):
        self.command(HAND)
        self.assertEqual(len(csv_rows(self.out/"unknown_coverage.csv")),3)
        insufficient, = csv_rows(self.out/"insufficient_coverage.csv")
        self.assertEqual((insufficient["days"], insufficient["covered_count"]),("6","0"))
        self.assertEqual(csv_rows(self.out/"station_gaps.csv"),[])

    def test_split_coverage_separates_gaps_and_bounds(self):
        coverage = self.scratch/"coverage.csv"
        coverage.write_text(f"station,element,start,end\n{A},PRCP,2023-12-30,2024-01-02\n"
                            f"{B},PRCP,2023-12-31,2023-12-31\n{B},PRCP,2024-01-02,2024-01-03\n")
        self.command(HAND,"--station",A,"--station",B,"--coverage",coverage)
        events = json_rows(self.out/"events.jsonl")
        self.assertEqual([e["start"] for e in events],["2023-12-31","2024-01-02"])
        self.assertTrue(all(e["duration_kind"] == "lower_bound" for e in events))
        self.assertEqual([e["right_boundary"] for e in events],["unknown_coverage","unknown_coverage"])
        shortages = csv_rows(self.out/"insufficient_coverage.csv")
        self.assertEqual([r["covered_count"] for r in shortages],["0","1","1","1"])
        self.assertEqual([r["days"] for r in csv_rows(self.out/"station_gaps.csv")],["4","1","2"])

    def test_leap_month_row_missing_and_padding_ignored(self):
        path = self.scratch / "partial.dly"
        january = A + "202401PRCP" + "    0T S"*31
        march = A + "202403PRCP" + "    0  S"*31
        # Measurement flag T without a QFLAG means a valid trace/zero.
        path.write_bytes(("\r\n".join((march,january))+"\r\n").encode())
        self.command([path],"--assume-window","--min-stations",1,start="2024-01-31",end="2024-03-01")
        gap, = csv_rows(self.out/"station_gaps.csv")
        self.assertEqual((gap["start"],gap["end"],gap["days"],gap["missing_row_days"],gap["duration_kind"]),
                         ("2024-02-01","2024-02-29","29","29","exact"))
        piece, = json_rows(self.out/"gap_evidence.jsonl")
        self.assertEqual((piece["row_month"],piece["source"],piece["line"]),("2024-02",None,None))
        self.assertEqual(csv_rows(self.out/"station_summary.csv")[0]["valid_zero_days"],"2")

    def test_inclusive_window_edges_and_known_absent_station(self):
        self.command([HAND[0]],"--assume-window","--station",A,"--station",B,
                     start="2024-01-01",end="2024-01-01")
        event, = json_rows(self.out/"events.jsonl")
        self.assertEqual((event["days"],event["left_boundary"],event["right_boundary"]), (1,"window_edge","window_edge"))
        self.assertEqual([r["duration_kind"] for r in csv_rows(self.out/"station_gaps.csv")],["lower_bound"]*2)

    def test_bad_input_fails_cleanly_then_valid_retry(self):
        bad = self.scratch/"bad.dly"
        good = HAND[0].read_bytes().splitlines()[0]
        for data in [b"abc",good+b"\n"+good, good[:21]+b"  x  "+good[26:], good[:15]+b"13"+good[17:]]:
            with self.subTest(data=data[:30]):
                bad.write_bytes(data+b"\n")
                self.command([bad],"--assume-window",success=False)
                self.assertFalse(self.out.exists())
                self.assertFalse(list(self.scratch.glob(".station-silence-*")))
        self.command(HAND,"--assume-window")
        before = (self.out/"analysis.json").read_bytes()
        self.command(HAND,"--assume-window",success=False)
        self.assertEqual((self.out/"analysis.json").read_bytes(),before)

    def test_coarse_year_coverage_is_rejected(self):
        coverage = self.scratch/"coarse.csv"
        coverage.write_text(f"station,element,start,end\n{A},PRCP,2023,2024\n")
        result = self.command(HAND,"--coverage",coverage,success=False)
        self.assertIn("YYYY-MM-DD", result.stderr)


class SweepComparison(unittest.TestCase):
    def test_endpoint_sweep_matches_240_daily_ledgers(self):
        gen = random.Random(916)
        base = date(2024,2,24).toordinal()
        for case in range(240):
            n, days = gen.randint(1,5),gen.randint(1,16)
            quorum, duration = gen.randint(1,n+1),gen.randint(1,days)
            roster = [str(i) for i in range(n)]
            # A day's state: ? unknown coverage, - known missing, + known valid.
            ledger = [{s:gen.choice("?-++-") for s in roster} for _ in range(days)]
            coverage, gaps = {},[]
            for s in roster:
                coverage[s] = list(runs([row[s] != "?" for row in ledger], base))
                for a,b in runs([row[s] == "-" for row in ledger], base):
                    gaps.append({"station":s,"a":a,"b":b,"id":f"{s}.{a}"})
            events, shortages = overlap("PRCP",(base,base+days-1),coverage,gaps,quorum,duration)
            membership = [[s for s in roster if row[s] == "-"] for row in ledger]
            expected = [(a,b) for a,b in runs([len(m) >= quorum for m in membership],base) if b-a+1 >= duration]
            actual = [(date.fromisoformat(e["start"]).toordinal(),date.fromisoformat(e["end"]).toordinal()) for e in events]
            self.assertEqual(actual,expected,case)
            for event,(a,b) in zip(events,expected):
                expanded = [seg["members"] for seg in event["segments"] for _ in range(seg["days"])]
                self.assertEqual(expanded,membership[a-base:b-base+1],case)
            seen = [i for short in shortages for i in range(date.fromisoformat(short["start"]).toordinal()-base,
                                                            date.fromisoformat(short["end"]).toordinal()-base+1)]
            self.assertEqual(seen,[i for i,row in enumerate(ledger) if sum(v != "?" for v in row.values()) < quorum],case)


def runs(mask, base):
    """Reference traversal from adjacent truth values."""
    start = None
    for i,enabled in enumerate([*mask,False]):
        if enabled and start is None:
            start = base+i
        elif not enabled and start is not None:
            yield start,base+i-1
            start = None


if __name__ == "__main__":
    unittest.main()
