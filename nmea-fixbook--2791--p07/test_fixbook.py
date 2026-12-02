"""Black-box acceptance checks. All assertions read the products on disk."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fixtures.make_sample import frame, gga, rmc

HERE = Path(__file__).resolve().parent

class FixbookTests(unittest.TestCase):
    def run_log(self, lines, *options, path=None):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        out = Path(temp.name) / "result"
        payload = ("\n".join(lines)+"\n").encode() if isinstance(lines, list) else lines
        proc = subprocess.run([sys.executable, str(HERE / "fixbook.py"),
                               str(path) if path else "-", "--out", str(out), *options],
                              input=payload, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        geo = json.loads((out/"fixes.geojson").read_bytes())
        self.assertEqual(geo["type"], "FeatureCollection")
        issues = [json.loads(line) for line in (out/"issues.jsonl").read_text().splitlines()]
        summary = json.loads((out/"summary.json").read_text())
        self.assertEqual(summary["issue_count"], len(issues))
        return geo["features"], issues, summary

    def test_open_fixture_has_expected_point_and_sources(self):
        feats, issues, s = self.run_log(b"", path=HERE/"fixtures/pynmeagps-nmea4sm.nmea")
        self.assertEqual((s["lines"], s["ignored"], len(feats), issues), (8, 6, 1, []))
        f = feats[0]
        self.assertEqual(f["properties"]["utc"], "2021-03-06T10:36:07Z")
        self.assertAlmostEqual(f["geometry"]["coordinates"][0], -(2+14.42462/60))
        self.assertAlmostEqual(f["geometry"]["coordinates"][1], 53+27.03942/60)
        self.assertEqual([x["line"] for x in f["properties"]["sources"]], [2,5])
        self.assertEqual(len(f["geometry"]["coordinates"]), 2)
        self.assertEqual(f["properties"]["sources"][1]["alt_msl_m"], 56)

    def test_midnight_both_ways(self):
        for g,r,date,expected in [
            ("000000.100", "235959.900", "311224", "2025-01-01T00:00:00.100000Z"),
            ("235959.900", "000000.100", "010125", "2024-12-31T23:59:59.900000Z")
        ]:
            for records in ([gga(g),rmc(r,date)], [rmc(r,date),gga(g)]):
                f = self.run_log(records)[0][0]["properties"]
                self.assertEqual(f["utc"],expected)
                self.assertEqual(abs(f["gga_minus_rmc_ms"]),200)

    def test_untrusted_checksum_cannot_anchor(self):
        bad = rmc("000000","010125")[:-2]+"XX"
        good = gga("000000")
        fs, issues, _ = self.run_log([bad, good, good[:-2]+"00",good[:-3]])
        self.assertEqual([f["properties"]["state"] for f in fs],["gga_only"])
        self.assertIsNone(fs[0]["geometry"])
        self.assertEqual({i["code"] for i in issues},
                         {"bad_checksum_format","checksum_mismatch","missing_checksum","gga_only"})

    def test_invalid_and_conflict_keep_both_source_rows(self):
        fs, issues, _ = self.run_log([rmc("123000","010125",status="V"),gga("123000",q="0"),
                                      gga("123001",lon="00330.000"),rmc("123001","010125")])
        self.assertEqual([f["properties"]["state"] for f in fs],["invalid","conflict"])
        self.assertTrue(all(f["geometry"] is None for f in fs))
        self.assertGreater(fs[1]["properties"]["separation_m"],70000)
        self.assertEqual({x["line"] for x in issues},{1,2,3,4})

    def test_ties_and_repeated_days_have_no_artificial_pair(self):
        fs, issues, _=self.run_log([rmc("123000","010125"),gga("123000"),rmc("123000","020125")])
        self.assertEqual([f["properties"]["state"] for f in fs],["ambiguous"]*3)
        self.assertTrue(all(f["geometry"] is None for f in fs))
        self.assertEqual(next(i for i in issues if i["line"]==2)["candidate_lines"],[1,3])

    def test_talker_and_line_window_limit_anchors(self):
        other = frame(gga("123000")[1:-3].replace("GP","GN",1))
        fs, _, _=self.run_log([rmc("123000","010125"),other,"",gga("123000")],"--line-window","2")
        self.assertEqual([f["properties"]["state"] for f in fs],["rmc_only","gga_only","gga_only"])
        self.assertIsNotNone(fs[0]["geometry"])

    def test_receiving_status_and_modes(self):
        for a,b in [(gga("120000",q="6"),rmc("120000","010125",mode="E")),
                    (gga("120000",q="8"),rmc("120000","010125",mode="S")),
                    (gga("120000",q="9"),rmc("120000","010125")),
                    (gga("120000"),rmc("120000","010125",mode="N"))]:
            fs, issues, _=self.run_log([a,b])
            self.assertIsNone(fs[0]["geometry"])
            self.assertTrue(issues)

    def test_bad_calendar_time_and_coordinates_are_auditable(self):
        fs, issues, _= self.run_log([rmc("120000","300225"),gga("240000"),
                                     gga("120001",lon="18060.0"),rmc("120001","010125")])
        self.assertTrue(all(f["geometry"] is None for f in fs))
        self.assertTrue({"bad_date","bad_time","bad_position"} <= {x["code"] for x in issues})

    def test_checked_quality_zero_with_empty_position(self):
        fs, issues, _=self.run_log([frame("GPGGA,120000,,,,,0,00,99.9,,,,,,"),
                                     frame("GPRMC,120000,V,,,,,,,010125,,,N")])
        self.assertEqual(fs[0]["properties"]["state"],"invalid")
        self.assertIsNone(fs[0]["geometry"])
        self.assertTrue(all(i["raw"].startswith("$GP") for i in issues))

    def test_noise_and_empty_stream(self):
        fs, issues, s=self.run_log(b'\xff\nnoise\n\n')
        self.assertEqual((len(fs),s["lines"]),(0,3))
        self.assertEqual({i["line"] for i in issues},{1,2})
        self.assertEqual(self.run_log(b"")[2]["lines"],0)

    def test_zero_distance_at_antimeridian_and_poles(self):
        for lat, hemi, lon1, ew1, lon2, ew2 in [
            ("0000.000", "N", "18000.000", "E", "18000.000", "W"),
            ("9000.000", "N", "07200.000", "E", "12500.000", "W"),
            ("9000.000", "S", "00000.000", "E", "17900.000", "E"),
        ]:
            with self.subTest(latitude=lat, hemisphere=hemi):
                g = frame(f"GPGGA,120000,{lat},{hemi},{lon1},{ew1},1,08,1,0,M,0,M,,")
                r = frame(f"GPRMC,120000,A,{lat},{hemi},{lon2},{ew2},0,0,010126,,,A")
                fs, issues, _ = self.run_log([g, r], "--conflict-m", "0")
                self.assertEqual(fs[0]["properties"]["state"], "paired")
                self.assertEqual(fs[0]["properties"]["separation_m"], 0)
                self.assertEqual(issues, [])

    def test_zero_distance_threshold_still_discriminates_nearby_points(self):
        fs, issues, _ = self.run_log([gga("120000", lon="00230.000000001"),
                                     rmc("120000", "010126")], "--conflict-m", "0")
        self.assertEqual(fs[0]["properties"]["state"], "conflict")
        self.assertGreater(issues[0]["separation_m"], 0)

    def test_tolerance_never_rounds_up(self):
        records = [gga("120000.000001"), rmc("120000.000000","010126")]
        for ms, paired in [("0.0006", False), ("0.001", True), ("0.0011", True),
                           ("0.00099999999999999999999", False)]:
            with self.subTest(ms=ms):
                fs, _, summary = self.run_log(records, "--tolerance-ms", ms)
                self.assertEqual("paired" in summary["states"], paired)
                self.assertEqual(summary["settings"]["tolerance_ms"], float(ms))
                self.assertEqual(len(fs), 1 if paired else 2)

    def test_ambiguity_explains_dates_ties_and_competing_owners(self):
        fs, issues, _ = self.run_log(b"", path=HERE/"fixtures/ambiguity.nmea")
        ambiguous = {i["line"]: i for i in issues if i["code"] == "ambiguous"}
        self.assertEqual(len(fs), 8)
        dates = ambiguous[2]
        self.assertEqual(dates["reason"], "multiple_dates")
        self.assertEqual([(x["line"], x["gga_minus_rmc_ms"], x["gga_date"]) for x in dates["candidates"]],
                         [(1, 150, "2025-01-01"), (3, -50, "2025-01-02")])
        tie = ambiguous[4]
        self.assertEqual(tie["reason"], "equal_nearest")
        self.assertEqual([x["gga_minus_rmc_ms"] for x in tie["candidates"]], [-100,100])
        self.assertEqual([x["peer_best_line"] for x in tie["candidates"]], [4,4])
        contested = ambiguous[7]
        self.assertEqual(contested["reason"], "not_reciprocal")
        self.assertEqual(contested["candidates"][0]["peer_best_line"], 9)
        self.assertEqual(ambiguous[1]["candidates"][0]["peer_decision"], "multiple_dates")

    def test_ambiguity_evidence_survives_reversed_arrival_order(self):
        original = (HERE/"fixtures/ambiguity.nmea").read_text().splitlines()
        def evidence(lines):
            _, issues, _ = self.run_log(lines)
            return {i["raw"]: (i["reason"], sorted(
                (lines[c["line"]-1], c["gga_minus_rmc_ms"], c["gga_date"],
                 lines[c["peer_best_line"]-1] if c["peer_best_line"] else None)
                for c in i["candidates"])) for i in issues if i["code"] == "ambiguous"}
        self.assertEqual(evidence(original), evidence(original[::-1]))

    def test_cannot_replace_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, str(HERE/"fixbook.py"),"-","--out",d],
                               input=b"",capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(list(Path(d).iterdir()),[])

if __name__ == "__main__":
    unittest.main()
