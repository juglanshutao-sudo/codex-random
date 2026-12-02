import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROGRAM = HERE / "night_submission.py"
EXAMPLES = HERE / "examples"
HEADER = """#TYPE=extended
#OBSCODE=TST01
#SOFTWARE=simulated report
#DELIM=,
#DATE=JD
#OBSTYPE=CCD"""
FIELDS = "SS CYG,2460463.57,11.245,0.012,V,NO,STD,109,na,na,na,na,na,X123TEST,na".split(",")


def run(*args, data=None):
    return subprocess.run([sys.executable, str(PROGRAM), *map(str, args)],
                          input=data, capture_output=True, text=True, cwd=HERE)


def check(body, *args):
    process = run("--json", *args, "-", data=body)
    return process.returncode, json.loads(process.stdout)["reports"][0]


def observation(**changes):
    columns = "star date mag err band trans mtype cname cmag kname kmag air group chart notes".split()
    return ",".join(changes.get(key, val) for key, val in zip(columns, FIELDS))


class CommandTests(unittest.TestCase):
    def test_optional_overlap_and_other_filter_warning(self):
        body = HEADER + "\n" + "\n".join([observation(), observation(), observation(mag="12.0"),
                                         observation(band="O", notes="custom filter")])
        status, report = check(body, "--check-overlap", "--warnings-as-errors")
        self.assertEqual(status, 1)
        self.assertEqual(report['counts']['accepted'], 4)
        self.assertEqual([d['code'] for d in report['diagnostics']],
                         ['repeated-observation', 'overlapping-observation', 'webobs-other-filter'])
        self.assertIn('-:7', report['diagnostics'][0]['message'])

    def test_reference_files(self):
        p = run("--json", EXAMPLES / "night.txt", EXAMPLES / "issues.csv")
        self.assertEqual(p.returncode, 1, p.stderr)
        good, bad = json.loads(p.stdout)["reports"]
        self.assertEqual(good["counts"], dict(rows=3, accepted=3, rejected=0,
                                               detections=2, limits=1, warnings=0, errors=0))
        self.assertEqual([(g["observer"], g["date_format"], g["filter"], g["limits"])
                          for g in good["groups"]], [
                              ("TST01", "JD", "B", 0), ("TST01", "JD", "V", 0),
                              ("TST02", "HJD", "CV", 1)])
        found = {(d["line"], d["field"], d["code"]) for d in bad["diagnostics"]}
        self.assertEqual(found, {
            (8, "MAGNITUDE", "magnitude"), (9, "FILTER", "filter"),
            (9, "CNAME", "dif-comparison"), (10, "CMAG", "ensemble-magnitude"),
            (10, "KNAME", "ensemble-check"), (10, "NOTES", "transform-method"),
            (11, "ROW", "field-count"), (12, "DELIM", "locked-header")})
        self.assertEqual(bad["counts"]["rejected"], 4)

    def test_observer_and_excel_switch(self):
        body = HEADER + "\n" + observation() + "\n#date=excel\n#obscode=abc\n"
        good = observation(date="12/31/2007 12:59:59 a.m.", mag="<14.0")
        bad = observation(date="2/30/2007 01:00:00")
        status, report = check(body + good + "\n" + bad)
        self.assertEqual(status, 1)
        self.assertEqual(report["counts"]["accepted"], 2)
        self.assertEqual(report["groups"][0]["observer"], "ABC")
        self.assertEqual(report["diagnostics"][0]["line"], 11)

    def test_delimiter_forms_and_reference_case(self):
        for decl, delimiter in [("comma", ","), ("44", ","), ("tab", "\t"),
                                ("59", ";"), ("!", "!"), ("=", "="), ("9", "9")]:
            with self.subTest(decl=decl):
                record = delimiter.join(field.replace("9", "8") for field in FIELDS)
                status, report = check(HEADER.replace("DELIM=,", "DELIM="+decl) + "\n" + record)
                self.assertEqual(status, 0, report)

    def test_default_and_advisories(self):
        status, report = check(HEADER.replace("\n#OBSTYPE=CCD", "") + "\n" +
                               observation(mtype="abs", trans="yes"))
        self.assertEqual(status, 0)
        self.assertEqual({d["code"] for d in report["diagnostics"]},
                         {"default-ccd", "transform-method"})
        self.assertEqual(report["counts"]["accepted"], 1)

    def test_invalid_observer_does_not_leak_previous_attribution(self):
        body = "\n".join([HEADER, observation(), "#OBSCODE=é", observation(),
                          "#OBSCODE=TST02", observation()])
        status, report = check(body)
        self.assertEqual(status, 1)
        self.assertEqual([g["observer"] for g in report["groups"]], ["TST01", "TST02"])
        self.assertEqual(report["counts"]["rejected"], 1)
        self.assertIn((9, "header-context"), [(d["line"], d["code"]) for d in report["diagnostics"]])

    def test_structural_and_numeric_boundaries(self):
        cases = [
            (HEADER + "\n", "no-observations"),
            (HEADER + "\n\n" + observation(), "blank-line"),
            (HEADER.replace("DELIM=,", "DELIM=124") + "\n" + observation(), "delimiter"),
            (HEADER.replace("DATE=JD", "DATE=MJD") + "\n" + observation(), "header-enum"),
            (HEADER + "\n" + observation(band=" O"), "field-text"),
            (HEADER + "\n" + observation(date="1e10"), "date-value"),
            (HEADER + "\n" + observation(mag=">12.5"), "magnitude"),
            (HEADER + "\n" + observation(err="-0.02"), "uncertainty"),
            (HEADER + "\n" + observation(cmag="nan"), "number"),
            (HEADER + "\n" + observation(band="O"), "other-filter"),
            (HEADER + "\n" + observation(kmag="11.1"), "unnamed-reference"),
        ]
        for body, code in cases:
            with self.subTest(code=code):
                status, report = check(body)
                self.assertEqual(status, 1)
                self.assertIn(code, [d["code"] for d in report["diagnostics"]])

    def test_generated_group_totals(self):
        # Independent aggregate oracle: each observer contributes 9 detections
        # and 3 limits in each filter, split between JD/HJD by observer.
        lines = [HEADER]
        for obs, mode in (("A1", "JD"), ("B2", "HJD")):
            lines.extend(["#OBSCODE="+obs, "#DATE="+mode])
            for i in range(12):
                for band in ("V", "R", "B"):
                    lines.append(observation(mag="<17.2" if i % 4 == 0 else "12.41", band=band))
        status, report = check("\n".join(lines))
        self.assertEqual(status, 0)
        self.assertEqual(report["counts"]["accepted"], 72)
        self.assertEqual(report["counts"]["limits"], 18)
        self.assertEqual(len(report["groups"]), 6)
        for group in report["groups"]:
            self.assertEqual((group["detections"], group["limits"]), (9, 3))

    def test_blank_final_line_and_strict_warning(self):
        status, report = check(HEADER + "\n" + observation(trans="YES") + "\n",
                               "--warnings-as-errors")
        self.assertEqual(status, 1)
        self.assertEqual(report["counts"]["warnings"], 1)
        self.assertEqual(report["counts"]["errors"], 0)
        self.assertEqual(report["counts"]["accepted"], 1)

    def test_missing_input(self):
        self.assertEqual(run("--json", "absent.tsv").returncode, 2)


if __name__ == "__main__":
    unittest.main()
