import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from folio import run

EXAMPLES = Path(__file__).resolve().parents[1]/"examples"


class RawLimits(unittest.TestCase):
    def test_all_quality_states(self):
        # The six current readings cover both inclusive ends plus the two violations.
        codes = [-32768,-32767,32,40000,32767,99999]
        records = [s.split(",") for s in (EXAMPLES/"relay.dat").read_text().splitlines()]
        for fields, code in zip(records, codes):
            fields[2] = str(code)
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            dat = base/"range.dat"
            dat.write_text("\n".join(",".join(row) for row in records))
            run(EXAMPLES/"relay.cfg", dat, "-3", "2", "recorded", base/"window")
            with (base/"window"/"waveform.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            m = json.loads((base/"window"/"window.json").read_text())
        self.assertEqual([r["A1_quality"] for r in rows],
                         ["below_min","ok","ok","above_max","ok","missing"])
        self.assertEqual([int(r["A1_raw"]) for r in rows], codes)
        self.assertEqual([r["A1"] for r in rows],["-8194","-8193.75","6","9998","8189.75",""])
        self.assertEqual((m["analog"][0]["raw_min"],m["analog"][0]["raw_max"]),("-32767","32767"))
        self.assertEqual([(e["sample"], e["channel"], e["quality"], e["raw"])
                          for e in m["analog_exceptions"]],
                         [(1,"A1","below_min",-32768),(4,"A1","above_max",40000),(6,"A1","missing",99999)])

    def test_invalid_limits(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = base/"swapped.cfg"
            cfg.write_text((EXAMPLES/"relay.cfg").read_text().replace("-32767,32767","1,-1",1))
            with self.assertRaisesRegex(ValueError, "raw range"):
                run(cfg, EXAMPLES/"relay.dat", "-4", "4", "recorded", base/"no-export")
            self.assertFalse((base/"no-export").exists())
