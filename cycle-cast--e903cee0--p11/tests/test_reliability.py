import contextlib
from datetime import datetime
import io
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

from cyclecast import main
from intervals import audit_intervals, bounds, calibrate, coverage_stats
from model import Model
from series import Series
from verify_evidence import compare


class PortableEvidenceTests(unittest.TestCase):
    def test_numerical_tolerance_preserves_discrete_values(self):
        compare({"forecast":1.0,"actual":1,"weekly":10.0},{"forecast":1.000000001,"actual":1,"weekly":10.0})
        for ref, attempt in [([1],[]),(None,0),(12,12.0),(1.0,1.001),(1.0,float("nan")),
                             ({"weekly":10.0},{"weekly":10.000000001})]:
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                compare(ref,attempt)

    def test_output_alias_does_not_overwrite_input(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"predictions.csv"
            p.write_text("timestamp,count\n2020-01-01T00:00,1\n")
            link=p.with_suffix(".json")
            link.symlink_to(p)
            for args in (["fit",str(p),"--model",str(link)],["backtest",str(p),"--out",directory]):
                err=io.StringIO()
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(err):
                    main(args)
                self.assertIn("overwrite input data",err.getvalue())
                self.assertEqual(p.read_text(),"timestamp,count\n2020-01-01T00:00,1\n")

    def test_fractional_training_row_count_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"model.json"
            path.write_text(json.dumps(dict(schema="cycle-cast.ridge.v1",fit_rows=24.3)))
            with self.assertRaisesRegex(ValueError,"integer"):
                Model.load(path)


class IntervalTests(unittest.TestCase):
    def test_finite_rank_missing_and_nonnegative_lower_bound(self):
        blocks=[(str(i),[dict(lead=1,forecast=3,actual=3+2*i)]) for i in range(1,10)]
        blocks.append(("missing",[dict(lead=1,forecast=3,actual=None)]))
        radii=calibrate(blocks,1,.9)
        self.assertEqual(radii[1],dict(n=9,rank=9,radius=9.0))
        self.assertEqual(bounds(dict(lead=1,forecast=3),radii),dict(lower=0.0,upper=21.0))
        with self.assertRaisesRegex(ValueError,"too few"):
            calibrate(blocks[:-2],1,.9)

    def test_missing_label_and_inclusive_endpoints(self):
        rows=[dict(actual=v,lower=1,upper=4) for v in (None,0,1,4,5)]
        self.assertEqual(coverage_stats(rows),dict(n=4,missing=1,covered=2,below=1,above=1,
                                                 coverage=.5,mean_width=3.0))

    def test_test_targets_cannot_influence_frozen_radii_or_own_bounds(self):
        start=datetime(2020,1,1)
        y=10 + np.arange(600,dtype=float)%13
        def run(outcomes):
            return audit_intervals(Series(start,outcomes),10,3,12,6,.8)
        rows,report,_=run(y)
        changed=y.copy()
        # First test target starts at -30, followed by two more origins 12h apart.
        changed[-30:-24] += 800
        changed[-29]=np.nan
        other,r2,_=run(changed)
        self.assertEqual(report['fixed_radii'],r2['fixed_radii'])
        self.assertLess(report['calibration']['last_target'],report['test']['first_origin'])
        original=[r for r in rows if r['phase']=='test']
        altered=[r for r in other if r['phase']=='test']
        for a,b in zip(original[:6],altered[:6]):
            self.assertEqual((a['lower'],a['upper']),(b['lower'],b['upper']))
        self.assertNotEqual(original[6]['forecast'],altered[6]['forecast'])
        self.assertEqual(r2['overall']['missing'],1)
        self.assertEqual(r2['refreshed_calibration']['last_target'],r2['issued_from'])


if __name__ == "__main__":
    unittest.main()
