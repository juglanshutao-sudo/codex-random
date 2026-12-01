import unittest
from test_audit import events, one, sentence


def tagged(fields, wire):
    tag = sentence(fields)
    return b"\\" + tag[1:] + b"\\" + wire


class SourceTags(unittest.TestCase):
    def test_documented_secondary_source_header(self):
        # Documented u-blox secondary-source prefix and GGA body.
        raw = br"\s:1*78\$GPGGA,092725.00,4717.11399,N,00833.91590,E,1,08,1.01,499.6,M,48.0,M,,*5B"
        summary, = events(raw)
        self.assertEqual((summary["ignored"], summary["rejected"]), (1, 0))

    def test_multiplexed_independent_clocks_and_same_signal(self):
        a1, a2 = one(1,2,2,5), one(2,2,2,6)
        b1, b2 = one(1,2,2,35), one(2,2,2,36)
        rows = [tagged("s:A,c:100", a1), tagged("s:B,c:2", b1),
                tagged("c:100.050,s:A", a2), tagged("s:B,c:2.1", b2)]
        for profile in ("talker", "shared-pages"):
            e, f, stats = events(*rows, grouping=profile)
            self.assertEqual((e["source"], f["source"], stats["complete"]), ("A", "B", 2))
            self.assertEqual([s["sv"] for s in e["snapshot"]], [5,6])
            self.assertEqual([s["sv"] for s in f["snapshot"]], [35,36])
            tag = e["pages"][1]["variants"][0]["tags"][0]
            self.assertEqual((tag["line"],tag["receive_ns"]), (3,100050000000))
            self.assertTrue(rows[2].startswith(tag["wire"].encode()))

    def test_invalid_tag_cannot_attach_page(self):
        first = tagged("s:A", one(1,2,2))
        corrupt = tagged("s:A", one(2,2,2,24)).replace(b"s:A",b"s:B")
        d, e, stats = events(first, corrupt)
        self.assertEqual((d["code"], e["missing"], stats["accepted"]), ("tag_checksum_mismatch", [2], 1))
        for raw in [tagged("s:A,s:B", one()), tagged("s:,c:2", one()), tagged("s:weird/id", one()),
                    tagged("g:1-1-2,s:A", one()), b"1\t" + tagged("s:A,c:2", one())]:
            d, summary = events(raw)
            self.assertEqual((d["type"], summary["accepted"]), ("diagnostic",0))

    def test_regressions_and_untagged_records_are_source_scoped(self):
        rows = [tagged("s:A,c:5", one(1,2,2,1)), tagged("s:B,c:6", one(1,2,2,1)),
                one(1,1,1,1), tagged("s:A,c:4", one(2,2,2,2)), tagged("s:B,c:7", one(2,2,2,2))]
        reports = events(*rows)
        self.assertEqual([(r.get("source"), r["status"]) for r in reports[:-1]],
                         [("A","partial"),("B","complete"),(None,"complete"),("A","partial")])
        self.assertEqual(reports[0]["closed_by"], "clock_regression")
