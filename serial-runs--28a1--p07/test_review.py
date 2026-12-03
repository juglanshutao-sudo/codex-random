import csv
import io
import json
import unittest

from test_serial_runs import HERE, cap, custom, item, run


class ReviewCases(unittest.TestCase):
    sample = HERE / "examples/review-cases.xml"

    def rows(self, rid=None):
        args = [self.sample, "--format", "csv"]
        if rid:
            args.extend(["--record", rid])
        out = run(*args)
        self.assertEqual(out.returncode, 0, out.stderr)
        return list(csv.DictReader(io.StringIO(out.stdout)))

    def test_uncertain_captions_keep_only_explicit_break(self):
        rows = self.rows("REV-CAP")
        self.assertEqual([r["状态"] for r in rows], ["待核", "馆藏缺口", "待核"])
        self.assertEqual(rows[1]["显示"], "两条记录之间（卷期未定）")
        self.assertEqual(rows[1]["来源"], "863@2 + 863@3 + 853@1")

    def test_one_invalid_endpoint_is_enough(self):
        for left, right in [
            (item("1.1","a5","wg"), item("1.2","a10","i2000","j00")),
            (item("1.1","a5","wg","i2000","j13"), item("1.2","a10")),
            (item("1.1","a5","wg",ind=""), item("1.2","a10")),
            (item("1.1","a5","wg"), item("1.2","a10",ind="20")),
        ]:
            rows = custom([cap,left,right])
            self.assertNotIn("v.6-9", [r[3] for r in rows])
            self.assertTrue(any(r[2]=="待核" for r in rows))

    def test_nondense_group_list(self):
        rows = self.rows("REV-NONSEQ")
        self.assertEqual([r["状态"] for r in rows], ["待核"]*3)
        self.assertIn("连续",rows[0]["显示"])
        self.assertIn("1,3",rows[0]["$8"])

    def test_calendar_and_privacy(self):
        cited = json.loads(self.rows("REV-CALENDAR")[0]["字段依据"])
        by_tag = {f["ref"]: f["subfields"] for f in cited}
        self.assertIn(["x", "01"],by_tag["853@1"])
        self.assertNotIn("internal",str(by_tag))
        rows = custom([("866","1",["80","a文字","xprivate-866"])])
        self.assertNotIn("private-866",str(rows))

    def test_invalid_indicator_continues_collection(self):
        rows = self.rows()
        invalid = [r for r in rows if r["001"]=="REV-IND"]
        self.assertEqual(len(invalid),1)
        self.assertEqual(invalid[0]["状态"],"待核")
        self.assertEqual(json.loads(invalid[0]["字段依据"])[0]["indicators"],["4",""])
        self.assertEqual(rows[-1]["显示"],"v.12")

    def test_invalid_caption_and_text_indicators(self):
        rows = custom([("853","00",["81","av."]),item("1.1","a2")])
        self.assertTrue(all(r[2]=="待核" for r in rows))
        rows = custom([cap,item("1.1","a2",ind="2"),("866","",["81","a文字"])])
        self.assertTrue(all(r[2]=="待核" for r in rows))

class ReferenceCases(unittest.TestCase):
    def records(self, rid):
        out = run(HERE / "examples/reference-cases.xml", "--format", "csv", "--record", rid)
        self.assertEqual(out.returncode, 0, out.stderr)
        return list(csv.DictReader(io.StringIO(out.stdout)))

    def test_two_level_endpoints_match_dp09(self):
        rows = self.records("DP09-PAIRED-ENDS")
        self.assertEqual([r["显示"] for r in rows], ["v.1:[no.]1-v.7:[no.]12"])
        raw = json.loads(rows[0]["字段依据"])[0]["subfields"]
        self.assertIn(["a", "1-7"], raw)
        self.assertIn(["b", "1-12"], raw)

    def test_two_level_endpoints_preserve_leading_zeroes(self):
        rows = custom([cap,item("1.1","a01-07","b01-12",ind="0")])
        self.assertEqual(rows[0][3],"v.01:no.01-v.07:no.12")

    def test_open_range_and_combined_issue_are_preserved(self):
        for b in ("01-", "01/12"):
            rows = custom([cap,item("1.1","a1-7","b"+b,ind="0")])
            self.assertEqual(rows[0][3],"v.1-7:no."+b)

    def test_calendar_change_does_not_expand_summary(self):
        rows = self.records("LOC-CALENDAR")
        self.assertEqual([r["显示"] for r in rows], ["v.113-123(1923-1928)"])
        caption = json.loads(rows[0]["字段依据"])[1]
        self.assertIn(["x","01,07"],caption["subfields"])

    def test_year_only_nongap(self):
        rows = self.records("LOC-NONGAP")
        self.assertEqual([r["状态"] for r in rows], ["持有（压缩）","非馆藏缺口","持有（压缩）"])
        self.assertEqual(rows[1]["显示"],"1916年")
        self.assertEqual(rows[1]["来源"],"863@2 + 863@3 + 853@1")

    def test_chronology_only_modern_fields(self):
        rows = custom([("853","0",["81","i(year)"]), item("1.1","i1895-1900","wg"),
                       item("1.2","i1904-1910")])
        self.assertEqual(rows[1][3],"1901-1903年")



if __name__ == "__main__":
    unittest.main()
