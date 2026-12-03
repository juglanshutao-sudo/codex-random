import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest

from debian_symbols import Snapshot, compare
from elf_refs import parse
from floor import compare_scenarios, evaluate, render, scenario

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "fixtures/architectures"
Z = ROOT / "fixtures/zlib"
V = ROOT / "evidence/v0"


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "lib.symbols"

    def snap(self, body):
        self.path.write_text("libfloor.so.2 libfloor2 #MINVER#\n" + body)
        return Snapshot(self.path, "amd64")

    def test_debian_versions_and_ties(self):
        self.assertLess(compare("1:2.0~rc1-1", "1:2.0-1"), 0)
        self.assertLess(compare("1:2.0-1", "2:0.1-1"), 0)
        self.assertEqual(compare("1.0", "1.0-0"), 0)

    def test_real_dpkg_oracle(self):
        report = compare_scenarios(scenario(Z / "old.json"), scenario(Z / "next.json"))
        for side, name in [("L", "old"), ("R", "next")]:
            cell = report["cells"][report["actual"][side]]
            self.assertEqual(cell["status"], "complete")
            expected = (V/f"{name}.depends").read_text().strip().split("=", 1)[1]
            self.assertEqual(cell["packages"]["zlib1g"]["depends"], expected)
        self.assertEqual(len(report["cells"]), 4)
        self.assertIn("crc32_combine_gen", render(report))

    def test_architecture_dpkg_projection_and_include(self):
        snap = Snapshot(F / "A.symbols", "arm64")
        active = snap.libs["libfloor.so.2"]["symbols"]
        self.assertEqual(set(active), {"base@LIB_1", "twin@LIB_2"})
        self.assertEqual(active["base@LIB_1"]["source"]["includes"], ["A.symbols:3"])
        # Compare with dpkg's installed source-symbol projection on both hosts.
        perl = ('my ($f,$a)=@ARGV; my $s=Dpkg::Shlibs::SymbolFile->new(file=>$f,arch=>$a);'
                '$s->output(\\*STDOUT);')
        for arch in ("amd64", "arm64"):
            result = run(["perl", "-MDpkg::Shlibs::SymbolFile", "-e", perl,
                          str(F/"A.symbols"), arch], text=True, capture_output=True, check=True)
            oracle = {line.split()[0] for line in result.stdout.splitlines() if line.startswith(" ")}
            self.assertEqual(set(Snapshot(F/"A.symbols", arch).libs["libfloor.so.2"]["symbols"]), oracle)

    def test_factorial_ties_and_selected_build(self):
        report = compare_scenarios(scenario(F/"arm64.json"), scenario(F/"amd64.json"))
        self.assertEqual(len(report["cells"]), 8)
        x = report["cells"]["R/R/R"]["packages"]["libfloor2"]
        self.assertEqual(x["build_floor"], "2:0.1-1")
        self.assertEqual(x["symbol_floor"], "1:2.0-1")
        self.assertEqual({w["reference"]["symbol"] for w in x["symbol_witnesses"]}, {"fast", "twin"})
        self.assertEqual(report["cells"]["L/R/L"]["packages"]["libfloor2"]["known_floor"], "1:1.4-1")
        self.assertEqual(report["cells"]["L/L/R"]["status"], "partial")

    def test_strong_optional_outside_architecture(self):
        sc = scenario(F/"arm64-missing.json")
        cell = evaluate(Snapshot(sc["source"], sc["architecture"]), sc["refs"], {})
        problem, = cell["unresolved"]
        self.assertEqual(problem["kind"], "architecture_excluded")
        self.assertTrue(problem["excluded"][0]["optional"])
        self.assertEqual(problem["reference"]["symbol"], "fast")

    def test_missing_build_and_recovery(self):
        sc = scenario(F/"unknown-build.json")
        snap = Snapshot(sc["source"], sc["architecture"])
        self.assertEqual(evaluate(snap, sc["refs"], None)["status"], "partial")
        self.assertEqual(evaluate(snap, sc["refs"], {})["status"], "complete")
        equal = evaluate(snap, sc["refs"], {"libfloor-dev":"1:2.0-1"})
        self.assertEqual(equal["packages"]["libfloor2"]["driver"], "both")

    def test_unsupported_pattern_invalid_version_and_template(self):
        snap = self.snap(' (regex)foo.*@Base 1\n base@LIB_1 1 4\n invalid@LIB_1 abc\n')
        ref = scenario(F / "arm64.json")["refs"]
        issues = evaluate(snap, ref, {})["unresolved"]
        self.assertEqual({i["source"]["line"] for i in issues}, {2, 3, 4})
        self.assertEqual(issues[-1]["kind"], "unknown_template")

    def test_missing_library_symbol_and_unknown_provider(self):
        snap = self.snap(' other@Base 1\n')
        row = scenario(F / "arm64.json")["refs"][0]
        cases = [row, {**row, "soname":"libabsent.so"}, {**row, "soname":None},
                 {**row,"binding":"weak"}]
        result = evaluate(snap, cases, {})
        self.assertEqual([i["kind"] for i in result["unresolved"]],
                         ["symbol_missing","library_missing","provider_unknown"])
        self.assertEqual(len(result["unresolved_weak"]), 1)

    def test_preserves_version_index_and_unresolved_base(self):
        needs = """Version needs section '.gnu.version_r' contains 2 entries:
 0: Version: 1 File: libone.so  Cnt: 1
   Name: V1 Flags: none Version: 2
 8: Version: 1 File: libtwo.so  Cnt: 1
   Name: V1 Flags: none Version: 3
"""
        syms = """1: 0 0 FUNC GLOBAL DEFAULT UND foo@V1 (3)
2: 0 0 FUNC WEAK DEFAULT UND bar
3: 0 0 FUNC GLOBAL DEFAULT UND foo@V1
"""
        refs = parse("app", syms, needs)
        self.assertEqual([r["soname"] for r in refs], ["libtwo.so",None,None])
        self.assertEqual(refs[1]["binding"], "weak")

    def test_include_errors(self):
        snap = self.snap('#include "lib.symbols"\n#include "missing.symbols"\n')
        self.assertEqual([i["source"]["line"] for i in snap.issues], [2,3])
        self.assertIn("cycle", snap.issues[0]["detail"])

    def test_reopen_and_invalid_inputs(self):
        base = ["python3", "-B", str(ROOT/"floor.py")]
        path = self.path.with_suffix(".json")
        cp = run([*base, "compare", str(F/"arm64-missing.json"), str(F/"amd64.json"),
                  "--json", str(path)], text=True, capture_output=True)
        self.assertEqual(cp.returncode, 2)
        reopened = run([*base, "render", str(path)], text=True, capture_output=True, check=True)
        self.assertEqual(cp.stdout,reopened.stdout)
        path.write_text("[]")
        invalid = run([*base, "compare", str(path), str(F/"amd64.json")], text=True, capture_output=True)
        self.assertEqual(invalid.returncode, 1)
        self.assertIn("expected", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
