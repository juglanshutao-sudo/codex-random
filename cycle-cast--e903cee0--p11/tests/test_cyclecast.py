import csv
from datetime import datetime
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np

from evaluation import backtest
from model import LAGS, N_FEATURES, WARMUP, Model, fill_history, fit, forecast
from series import HOUR, Series, read_series

ROOT = Path(__file__).resolve().parents[1]
START = datetime(2024, 1, 1)


class ClockAndModelTests(unittest.TestCase):
    def test_explicit_gap_and_zero(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"x.csv"
            path.write_text("timestamp,count\n2024-01-01T00:00,0\n2024-01-01T02:00,6\n")
            s = read_series(path)
            self.assertEqual(s.start, START)
            np.testing.assert_equal(s.values, [0,np.nan,6])

    def test_reject_ambiguous_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"x.csv"
            for line in ("2024-01-01T01:00,-1","2024-01-01T00:00,3","2024-01-01T00:30,1",
                         "2024-01-01T01:00+00:00,3","2024-01-01T01:00,1,extra"):
                with self.subTest(line=line), self.assertRaises(ValueError):
                    path.write_text("timestamp,count\n2024-01-01T00:00,0\n"+line+"\n")
                    read_series(path)

    def test_gap_fills_follow_clock(self):
        y = np.arange(400,dtype=float)
        y[[1,30,200]] = np.nan
        filled = fill_history(y)
        self.assertEqual(tuple(filled[[1,30,200]]), (0,6,32))

    def test_recursive_inputs_beyond_one_week(self):
        weights = np.zeros(N_FEATURES)
        weights[-len(LAGS)] = 1
        history = np.arange(WARMUP,dtype=float)
        m = Model(START,1.0,weights,history,100)
        rows = forecast(m,170)
        self.assertEqual(rows[0]["forecast"],WARMUP)
        self.assertEqual(rows[-1]["forecast"],WARMUP+169)
        self.assertEqual(rows[0]["weekly"],history[-168])
        self.assertEqual(rows[168]["weekly"],history[-168])
        self.assertEqual(rows[0]["timestamp"],"2024-01-01T01:00")
        np.testing.assert_equal(history,np.arange(WARMUP))

    def test_fit_uses_observed_targets_and_reload_is_exact(self):
        values = np.full(420,32.0)
        values[350:360] = np.nan
        m = fit(START,values)
        self.assertEqual(m.fit_rows, 420-WARMUP-10)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"model.json"
            m.save(path)
            reloaded = Model.load(path)
            self.assertEqual(forecast(reloaded,175),forecast(m,175))
            self.assertEqual(forecast(m,175)[-1]["forecast"],32.0)
            obj = json.loads(path.read_text())
            obj["history"].pop()
            path.write_text(json.dumps(obj))
            with self.assertRaisesRegex(ValueError,"dimensions"):
                Model.load(path)

    def test_holdout_outcomes_cannot_change_its_predictions(self):
        values = 10 + np.arange(600,dtype=float)%24
        original = Series(START,values)
        changed = values.copy()
        changed[-72:-48] += 800
        changed[-69] = np.nan
        rows_a,_ = backtest(original,2,48,24)
        rows_b,summary = backtest(Series(START,changed),2,48,24)
        for a,b in zip(rows_a[:24], rows_b[:24]):
            self.assertEqual((a['forecast'],a['weekly']),(b['forecast'],b['weekly']))
        self.assertNotEqual(rows_a[-1]['forecast'], rows_b[-1]['forecast'])
        self.assertEqual(summary["overall"]["n"],47)
        self.assertEqual(summary["missing_targets"],1)

    def test_require_training_history_and_nonoverlap(self):
        with self.assertRaisesRegex(ValueError,"warmup"):
            fit(START, np.ones(359))
        with self.assertRaisesRegex(ValueError,"step"):
            backtest(Series(START,np.ones(600)), 2,5,24)

    def test_offline_cli_workflow_and_real_counts(self):
        data = ROOT/"data/hourly.csv.gz"
        s = read_series(data)
        self.assertEqual((len(s.values), np.isfinite(s.values).sum()),(17544,17379))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"model.json"
            def cli(*args):
                return subprocess.run([sys.executable,str(ROOT/"cyclecast.py"),*map(str,args)],
                                      capture_output=True,text=True,check=True)
            cli("fit",data,"--model",path)
            issued = list(csv.DictReader(io.StringIO(cli("forecast",path,"--horizon",27).stdout)))
            self.assertEqual(len(issued),27)
            self.assertEqual(issued[0]["timestamp"],"2013-01-01T00:00")
            cli("backtest",data,"--folds",2,"--step",48,"--horizon",12,"--out",d)
            summary = json.loads((Path(d)/"summary.json").read_text())
            self.assertEqual(len(summary["by_origin"]),2)
            self.assertGreater(summary["overall"]["n"],0)
            self.assertEqual(summary["overall"]["n"]+summary["missing_targets"],24)


if __name__ == "__main__":
    unittest.main()
