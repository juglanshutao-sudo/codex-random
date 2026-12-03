"""Black-box verification through the actual CLI. Requires Python 3.8+ and Node 18+."""
import copy
import csv
import hashlib
import io
import json
import random
import subprocess
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"


def load(name):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf-8"))


def call(*args, data=None):
    return subprocess.run(
        ["node", str(ROOT / "batchwater.cjs"), *map(str, args)],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
        check=False,
    )


class BatchAudit(unittest.TestCase):
    def successful_json(self, args, status=0, data=None):
        proc = call(*args, data=data)
        self.assertEqual(proc.returncode, status, proc.stderr.decode())
        self.assertEqual(proc.stderr, b"")
        return json.loads(proc.stdout)

    def from_object(self, job, status=0, places=3):
        return self.successful_json(["-", "--places", places], status, json.dumps(job).encode())

    def test_release_is_distinct_from_future_match(self):
        job = load("delayed")
        output = self.from_object(job, status=3)
        before, released, usable = output["batches"]
        d = before["diagnostics"][0]
        self.assertEqual(d["next_release_effective_at"], "2026-09-01T03:00:00.000Z")
        self.assertEqual(d["next_available_at"], "2026-09-01T04:00:00.000Z")
        self.assertEqual(released["diagnostics"][0]["code"], "EXPIRED")
        self.assertEqual(usable["bins"][0]["match"], "MATCH")
        job["samples"].pop()
        self.assertIsNone(self.from_object(job, status=3)["batches"][0]["diagnostics"][0]["next_available_at"])

    def test_first_ready_requires_joint_coverage_and_meterable_water(self):
        job = load("overlap")
        rows = self.from_object(job, status=3)["batches"]
        self.assertEqual([row["status"] for row in rows], ["HOLD"] * 5 + ["READY"])
        self.assertEqual(rows[2]["diagnostics"][1]["code"], "CONFLICT")
        self.assertEqual(rows[4]["diagnostics"][0]["code"], "NEGATIVE_WATER")
        for row in rows[:-1]:
            recovery = row["next_ready"]
            self.assertEqual(recovery["at"], "2026-09-01T00:15:00.000Z")
            self.assertEqual(recovery["meter_water"], rows[-1]["meter_water"])
            self.assertEqual([b["sample_ids"] for b in recovery["bins"]], [["sand-2"], ["stone-d"]])
        records = list(csv.DictReader(io.StringIO(call(EXAMPLES / "overlap.json", "--format", "csv").stdout.decode())))
        self.assertEqual(json.loads(records[0]["next_ready_json"]), rows[0]["next_ready"])
        job["samples"].pop()
        self.assertIsNone(self.from_object(job, status=3)["batches"][0]["next_ready"])

    def test_public_example_original_units(self):
        path = EXAMPLES / "aci.json"
        report = self.successful_json([path])
        self.assertEqual(report["input_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(report["mass_unit"], "lb")
        b = report["batches"][0]
        quantities = [[line[key]["exact"] for key in ("dry_target", "wet_mass", "free_water")]
                      for line in b["bins"]]
        self.assertEqual(quantities, [["1300", "1378", "65"], ["1900", "1957", "19"]])
        self.assertEqual(b["meter_water"]["exact"], "236")
        self.assertEqual([b[k]["exact"] for k in ("dry_residual", "effective_water_residual")], ["0", "0"])

    def test_shift_and_csv(self):
        file = EXAMPLES / "shift.json"
        rows = self.successful_json([file])["batches"]
        for b, (sand, stone, water) in zip(rows, [(520, 1005, 180), (530, 1005, 170), (530, 1030, 145)]):
            self.assertEqual([int(x["wet_mass"]["exact"]) for x in b["bins"]], [sand, stone])
            self.assertEqual(int(b["meter_water"]["exact"]), water)
            self.assertEqual(b["aggregate_plus_added"]["exact"], "1705")
        self.assertEqual(rows[0]["bins"][1]["free_water"]["exact"], "-15")
        p = call(file, "--format", "csv", "--places", "2")
        self.assertEqual(p.returncode, 0)
        table = list(csv.DictReader(io.StringIO(p.stdout.decode())))
        self.assertEqual(len(table), 6)
        self.assertEqual(table[2]["wet_mass"], "530.00")
        self.assertEqual(json.loads(table[2]["samples_json"])[0]["id"], "S-1030")
        self.assertEqual(table[2]["meter_water_exact"], "170")

    def test_temporal_decisions_and_holds(self):
        path = EXAMPLES / "edges.json"
        bs = {b["batch"]: b for b in self.successful_json([path], 3)["batches"]}
        holds = {k: b["diagnostics"][0]["code"] for k, b in bs.items() if b["status"] == "HOLD"}
        self.assertEqual(holds, {"no-history": "UNCOVERED", "stale-before-release": "STALE",
                                "conflict-arrives": "CONFLICT", "negative": "NEGATIVE_WATER", "expired": "EXPIRED"})
        self.assertTrue(all(bs[k]["meter_water"] is None for k in holds))
        self.assertEqual(bs["negative"]["required_water"]["exact"], "-2")
        self.assertIsNone(bs["conflict-arrives"]["effective_water_residual"])
        self.assertEqual(bs["no-history"]["diagnostics"][0]["next_available_at"], "2026-06-12T00:00:00.000Z")
        self.assertEqual(bs["late-arrives"]["bins"][0]["samples"][0]["age_ms"], 15 * 60000)
        self.assertEqual([s["id"] for s in bs["duplicate-agrees"]["bins"][0]["samples"]], ["late", "late-copy"])
        self.assertEqual(bs["at-age-limit"]["meter_water"]["exact"], "3")
        self.assertEqual(bs["recovered-half"]["meter_water"]["exact"], "2")
        p = call(path, "--format", "csv")
        self.assertEqual(p.returncode, 3)
        negative = next(r for r in csv.DictReader(io.StringIO(p.stdout.decode())) if r["batch"] == "negative")
        self.assertEqual((negative["required_water_exact"], negative["meter_water"]), ("-2", ""))

    def test_absolute_time_order_independent_and_partial_coverage(self):
        job = load("shift")
        job["batches"][1]["batched_at"] = "2026-06-12T02:30:00Z"
        job["samples"].reverse()
        report = self.from_object(job)
        self.assertEqual(report["batches"][1]["bins"][0]["samples"][0]["id"], "S-1030")
        job["samples"] = [s for s in job["samples"] if s["bin"] != "stone"]
        row = self.from_object(job, 3)["batches"][0]
        self.assertEqual([r["match"] for r in row["bins"]], ["MATCH", "UNCOVERED"])
        self.assertEqual(row["bins"][0]["wet_mass"]["exact"], "520")
        self.assertIsNone(row["required_water"])
        self.assertIsNone(row["diagnostics"][0]["next_available_at"])

    def test_generated_fraction_oracle(self):
        rng = random.Random(8127)
        job = load("shift")
        model = job["recipes"][0]
        measured = [s for s in job["samples"] if s["id"] in ("S-0800", "G-0745")]
        job["recipes"] = []
        job["samples"] = []
        job["batches"] = []
        expected = []
        for i in range(32):
            recipe = copy.deepcopy(model)
            recipe["id"] = "R" + str(i)
            scale = Fraction(rng.randint(1, 11), 4)
            target = Fraction(rng.randint(0, 12000), 100)
            recipe["effective_water"] = format(float(target), ".2f")
            wet, free = [], []
            for line, s0 in zip(recipe["bins"], sorted(measured, key=lambda s: s["bin"])):
                s = dict(s0)
                s["id"] += "-" + str(i)
                s["bin"] = line["bin"] = line["bin"] + str(i)
                ssd = Fraction(rng.randint(1, 220000), 100)
                a = Fraction(rng.randint(0, 900), 100)
                m = Fraction(rng.randint(0, 1500), 100)
                line.update(ssd_mass=format(float(ssd), ".2f"), absorption_pct=format(float(a), ".2f"))
                s["total_moisture_pct"] = format(float(m), ".2f")
                job["samples"].append(s)
                od = scale * ssd / (1 + a / 100)
                wet.append(od * (1 + m / 100))
                free.append(wet[-1] - ssd * scale)
            job["recipes"].append(recipe)
            job["batches"].append({"id": "B" + str(i), "recipe": recipe["id"],
                                   "batched_at": "2026-06-12T10:00:00+08:00", "scale": str(float(scale))})
            expected.append((wet, free, target * scale - sum(free)))
        report = self.from_object(job, 3 if any(row[2] < 0 for row in expected) else 0, places=0)
        for row, (wet, free, required) in zip(report["batches"], expected):
            self.assertEqual([Fraction(line["wet_mass"]["exact"]) for line in row["bins"]], wet)
            self.assertEqual([Fraction(line["free_water"]["exact"]) for line in row["bins"]], free)
            self.assertEqual(Fraction(row["required_water"]["exact"]), required)
            self.assertEqual(row["effective_water_residual"]["exact"], "0")
            self.assertTrue(all(line["dry_residual"]["exact"] == "0" for line in row["bins"]))
            self.assertEqual(row["status"], "HOLD" if required < 0 else "READY")

    def test_zero_meter_and_negative_below_display_resolution(self):
        base = load("edges")
        base["samples"] = [base["samples"][0]]
        base["batches"] = [base["batches"][1]]
        base["samples"][0]["total_moisture_pct"] = "4"
        zero = self.from_object(base)["batches"][0]
        self.assertEqual(zero["meter_water"]["exact"], "0")
        base["samples"][0]["total_moisture_pct"] = "4.0000001"
        b = self.from_object(base, 3)["batches"][0]
        self.assertEqual(b["required_water"], {"exact": "-1/10000000", "display": "0.000"})
        self.assertIsNone(b["meter_water"])

    def test_invalid_input(self):
        def set_path(job, path, value):
            target = job
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value

        changes = [
            (["mass_unit"], "mixed"), (["moisture_basis"], "surface_over_ssd"),
            (["absorption_basis"], "wet"), (["max_sample_age_minutes"], True),
            (["batches", 0, "scale"], "0"), (["batches", 0, "batched_at"], "2026-02-30T02:03:05Z"),
            (["batches", 0, "batched_at"], "2026-02-28T02:03:05"),
            (["batches", 0, "recipe"], "absent"), (["samples", 0, "bin"], "unknown"),
            (["samples", 0, "id"], "G-0745"), (["samples", 0, "total_moisture_pct"], 6),
            (["samples", 0, "total_moisture_pct"], "-1"), (["recipes", 0, "effectiv_water"], "30"),
            (["samples", 0, "released_at"], "2022-01-01T00:00:00Z"),
            (["recipes", 0, "bins", 1, "bin"], "sand"),
        ]
        for path, value in changes:
            with self.subTest(path=path, value=value):
                job = load("shift")
                set_path(job, path, value)
                p = call("-", data=json.dumps(job).encode())
                self.assertEqual(p.returncode, 2)
                self.assertFalse(p.stdout)
                self.assertTrue(p.stderr)
        p = call("-", data=b'{"x":1,"\\u0078":2}')
        self.assertIn(b"duplicate JSON member", p.stderr)
        self.assertEqual(call("-", data=b"\xff").returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
