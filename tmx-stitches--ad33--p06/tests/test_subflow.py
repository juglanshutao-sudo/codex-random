import unittest

from test_stitches import report


class SubflowTests(unittest.TestCase):
    def test_move_out_of_tooltip(self):
        left = '<ph x="1">[tip:<sub><ph x="2">[N]</ph></sub>]</ph>'
        right = '<ph x="1">[tip]</ph><ph x="2">[N]</ph>'
        row = report(left, right)
        self.assertEqual(row["status"], "difference")
        finding, = row["findings"]
        self.assertEqual((finding["code"],finding["x"]), ("subflow-change","2"))
        self.assertEqual(finding["source_flow"][0]["owner_x"], "1")
        self.assertEqual(finding["target_flow"], [])
        self.assertEqual(report(right, left)["status"], "difference")

    def test_sibling_code_order_is_free(self):
        tip = '<ph x="1"><sub><ph x="2"/><ph x="3"/></sub></ph>'
        reordered = '<ph x="1"><sub><ph x="3"/><ph x="2"/></sub></ph>'
        icon = '<ph x="4"/>'
        self.assertEqual(report(tip + icon, icon + reordered)["status"], "pass")

    def test_changed_owner_and_depth(self):
        a = '<ph x="1"><sub><ph x="2"/></sub></ph><ph x="3"/>'
        b = '<ph x="1"/><ph x="3"><sub><ph x="2"/></sub></ph>'
        self.assertEqual(report(a, b)["findings"][0]["code"], "subflow-change")
        c = '<ph x="1"><sub><ph x="3"><sub><ph x="2"/></sub></ph></sub></ph>'
        changed = {f["x"] for f in report(a,c)["findings"] if f["code"] == "subflow-change"}
        self.assertEqual(changed, {"2","3"})

    def test_ambiguous_owner_or_sibling_subs(self):
        a = '<ph><sub><ph x="2"/></sub></ph>'
        codes = [f["code"] for f in report(a,a)["findings"]]
        self.assertIn("subflow-unresolved", codes)
        a = '<ph x="1"><sub><ph x="2"/></sub><sub>other</sub></ph>'
        b = '<ph x="1"><sub>autre</sub><sub><ph x="2"/></sub></ph>'
        row = report(a,b)
        self.assertEqual(row["status"], "review")
        self.assertEqual(row["findings"][0]["code"], "subflow-unresolved")

    def test_ept_owner_uses_bpt_x(self):
        a = '<bpt x="6" i="1"/>A<ept i="1"><sub><ph x="2"/></sub></ept>'
        b = a.replace('i="1"','i="9"')
        self.assertEqual(report(a,b)["status"], "pass")
        c = '<bpt x="6" i="4"><sub><ph x="2"/></sub></bpt>A<ept i="4"/>'
        self.assertEqual(report(a,c)["findings"][0]["code"], "subflow-change")
