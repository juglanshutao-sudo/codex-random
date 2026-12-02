import csv
import tempfile
import unittest
from pathlib import Path

from screen import read_sites, run


class NumericTests(unittest.TestCase):
    def test_numeric_grammar(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sites, records = root / "sites.csv", root / "obs.csv"
            header = "institutionID,institutionName,decimalLatitude,decimalLongitude\n"
            sites.write_text(header+"A,An institution,+5.1e1,-.2E+0\n")
            with records.open("w", newline="") as stream:
                w = csv.writer(stream)
                w.writerow(["occurrenceID","decimalLatitude","decimalLongitude","coordinateUncertaintyInMeters"])
                w.writerows([
                    ("bad_lat","5_1","-.2","10"), ("bad_u","51","-.2","1_0"),
                    ("bad_lon", "51","-０.２","10"), ("bad_unit","51","-.2","10m"),
                    ("bad_decimal","51","-0,2","10"), ("valid"," +51. ","-.2e0","1E+1"),
                ])
            run(records,sites,root/"screen",100)
            with (root/"screen"/"records.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual([x["reason"] for x in rows], ["invalid_coordinates","invalid_uncertainty",
                             "invalid_coordinates","invalid_uncertainty","invalid_coordinates","point_near"])
            with (root/"screen"/"matches.csv").open() as stream:
                self.assertEqual([x["occurrenceID"] for x in csv.DictReader(stream)], ["valid"])
            for bad in ("5_1", "NaN", "0x10", "51N", "５１"):
                sites.write_text(header+f"A,institution,{bad},0\n")
                with self.subTest(value=bad), self.assertRaisesRegex(ValueError, "invalid coordinates"):
                    read_sites(sites)
