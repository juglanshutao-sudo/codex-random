"""End-to-end contract; a closed-form expected assignment is independent of the matcher."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import policy
from fits_primary import literal
from make_sample import build, image


def digest(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def cli(root, libraries, expect, profile=None):
    argv = [sys.executable, "-B", str(ROOT / "calframe.py"), "--lights", str(root / "lights"),
            "--profile", str(profile or ROOT / "sample/profile.json"), "--format", "json"]
    for folder in libraries:
        argv.extend(["--masters", str(root / "masters" / folder)])
    result = subprocess.run(argv, capture_output=True, text=True)
    if result.returncode != expect:
        raise AssertionError((result.returncode, result.stderr, result.stdout[:500]))
    return json.loads(result.stdout) if result.stdout else result.stderr


class Contract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        build(self.root)
        self.profile = policy.load_profile(ROOT / "sample/profile.json")

    def test_fixture_and_three_phase_acceptance(self):
        before = digest(self.root)
        archived = {k: v for k, v in digest(ROOT / "sample").items() if k != "profile.json"}
        self.assertEqual(before, archived)
        report = cli(self.root, ["common", "gaps"], 1)
        self.assertEqual([r["covered"] for r in report["lights"]], [True, False, False])
        blue = report["lights"][1]["masters"]
        flat = next(c for c in blue["flat"]["candidates"] if c["master"].endswith("M005.fits"))
        dark = next(c for c in blue["dark"]["candidates"] if c["master"].endswith("M004.fits"))
        self.assertEqual(blue["flat"]["state"], "unknown")
        self.assertEqual(flat["reasons"], [{"field": "bin_y", "test":"unknown", "light":"known", "master":"absent"}])
        self.assertEqual(dark["reasons"], [{"field":"temperature_C", "test":"mismatch", "light":"-10",
                                           "master":"-4", "delta":"6", "tolerance":"1"}])
        self.assertEqual([(g["kind"], len(g["lights"])) for g in report["needs"]], [("dark",2),("flat",2)])
        fixed = cli(self.root, ["common", "repaired"], 0)
        self.assertTrue(fixed["summary"]["ready"])
        self.assertEqual(fixed["needs"], [])
        expected = [["M002","M003","M001"], ["M006","M007","M001"], ["M006","M007","M001"]]
        for row, desired in zip(fixed["lights"],expected, strict=True):
            self.assertEqual([Path(row["masters"][typ]["best"][0]).stem for typ in ("dark","flat","bias")], desired)
        tie = cli(self.root, ["common","repaired","tie","repaired"], 0)
        selected = tie["lights"][1]["masters"]["dark"]
        self.assertEqual(selected["state"], "tie")
        self.assertEqual([Path(p).stem for p in selected["best"]], ["M006","M008"])
        self.assertEqual(digest(self.root), before)

    def test_unknown_conflict_and_mixed_reasons(self):
        path = self.root / "lights/night-2/L002.fit"
        original = path.read_bytes()
        end = original.index(b"END".ljust(80))
        path.write_bytes(original[:end] + b"CAMERA  = 'unrelated'".ljust(80) + b"END".ljust(80) + original[end+160:])
        r = cli(self.root, ["common","gaps"], 1)
        light = next(a for a in r["inventory"] if a["path"] == str(path))
        self.assertEqual(light["facts"]["detector"]["state"], "conflict")
        self.assertEqual(len([x for x in r["inspect_lights"] if x["light"] == str(path)]), 3)
        self.assertTrue(all(str(path) not in g["lights"] for g in r["needs"]))
        red_flat = r["lights"][0]["masters"]["flat"]["candidates"][-1]
        self.assertEqual(red_flat["state"], "mismatch")
        self.assertEqual({x["test"] for x in red_flat["reasons"]}, {"mismatch","unknown"})

    def test_boundaries_and_scoring(self):
        for i, (temp, exposure) in enumerate([(-9,120.1),(-9.75,120.05),(-9,120.1001)]):
            image(self.root / f"masters/dist/D{i}.fits",
                  [("IMAGETYP","MASTER DARK"),("INSTRUME","CCD-A/West"),("GAIN",100),("OFFSET",20),
                   ("XBINNING",1),("YBINNING",1),("CCD-TEMP",temp),("EXPTIME",exposure)], i,"dark")
        r = cli(self.root, ["common","dist"], 1)["lights"][1]["masters"]["dark"]
        candidates = {Path(x["master"]).stem:x for x in r["candidates"]}
        self.assertEqual([candidates[k]["score"] for k in ("D0","D1","D2")], ["2","3/4",None])
        self.assertEqual([Path(p).stem for p in r["best"]], ["D1"])

    def test_windowed_readout(self):
        from windowed_demo import make
        import subprocess
        r = self.root/"demo"
        make(r)
        args = [sys.executable,"-B",str(ROOT/"calframe.py"),"--lights",str(r/"lights"),"--masters",str(r/"masters"),
                "--profile",str(ROOT/"examples/windowed-profile.json"),"--format","json"]
        out=json.loads(subprocess.check_output(args,text=True))
        dark=out["lights"][0]["masters"]["dark"]
        self.assertEqual([Path(v).stem for v in dark["best"]],["dark-ok"])
        reasons={Path(v["master"]).stem:{(x["field"],x["test"]) for x in v["reasons"]} for v in dark["candidates"]}
        self.assertIn(("roi_x","mismatch"),reasons["same-size-shifted"])
        self.assertIn(("roi_x","unknown"),reasons["no-origin"])
        self.assertIn(("readout_mode","mismatch"),reasons["fast"])
        args[args.index("--profile")+1]=str(ROOT/"sample/profile.json")
        legacy=json.loads(subprocess.check_output(args,text=True))
        self.assertEqual(len(legacy["lights"][0]["masters"]["dark"]["best"]),4)

    def test_nonvalue_simple_isolated(self):
        path = self.root/"masters/common/malformed.fit"
        raw = bytearray((self.root/"masters/common/M002.fits").read_bytes())
        raw[8:10] = b"  "
        path.write_bytes(raw)
        r = cli(self.root, ["common","repaired"], 1)
        self.assertEqual(r["summary"]["covered"],3)
        self.assertEqual([Path(x["path"]).name for x in r["input_problems"]],["malformed.fit"])

    def test_malformed_files_and_classification(self):
        lib = self.root / "masters/common"
        (lib / "short.fit").write_bytes(b" " * 75)
        (lib / "pixels.fit").write_bytes((lib / "M001.fits").read_bytes()[:2880])
        (lib / "raw.fit").write_bytes((lib / "M002.fits").read_bytes().replace(b"'MASTER DARK'", b"'DARK'       "))
        (lib / "compressed.fit.gz").write_bytes(b"")
        r = cli(self.root, ["common","repaired"], 1)
        self.assertEqual(r["summary"], {"ready":False,"lights":3,"covered":3,"masters":5,"problems":4})
        self.assertEqual({Path(x["path"]).name for x in r["input_problems"]},
                         {"short.fit","pixels.fit","raw.fit","compressed.fit.gz"})

    def test_quoted_syntax_and_alias_agreement(self):
        self.assertEqual(literal(" 'A/B ''3''' / note "), "A/B '3'")
        with self.assertRaises(ValueError):
            literal(" 'broken")
        data = {"EXPOSURE":["120 s"],"EXPTIME":["1.2D+05 ms"],"CCD-TEMP":["263.15 K"]}
        data["INSTRUME"] = ["A","A"]
        facts = policy.extract(data,self.profile)
        self.assertEqual((facts["exposure_s"]["state"],facts["exposure_s"]["value"]),("known","120"))
        self.assertEqual(facts["temperature_C"]["value"],"-10")
        self.assertEqual(facts["detector"]["value"],"A")
        data["INSTRUME"] = ["unknown"]
        self.assertEqual(policy.extract(data,self.profile)["detector"]["state"],"invalid")
        data["EXPOSURE"] = ["120 furlongs"]
        self.assertEqual(policy.extract(data,self.profile)["exposure_s"]["state"],"invalid")

    def test_invalid_profile_and_missing_input(self):
        p = self.root / "bad.json"
        p.write_text('{"name":"x","name":"y"}')
        self.assertIn("duplicate profile key", cli(self.root,["common"],2,p))
        self.assertIn("unavailable",cli(self.root,["absent"],2))
        p.write_text("[]")
        self.assertIn("expected named profile", cli(self.root,["common"],2,p))
        for folder in (self.root / "lights").glob("*/*"):
            folder.unlink()
        self.assertIn("no classified light",cli(self.root,["common"],1)["input_problems"][0]["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
