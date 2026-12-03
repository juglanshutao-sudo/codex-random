import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

from solver import solve, form, intervals, orbit_key

BERG = (5, 4, 0, 9, 7, 2, 8, 1, 3, 6, 10, 11)


class QuarryTests(unittest.TestCase):
    def test_known_row(self):
        result = solve(12, dict(enumerate(BERG)), {}, "full", 8, 1000)
        self.assertEqual([c["row"] for c in result["candidates"]], [list(BERG)])
        self.assertEqual(result["status"], "exhausted")

    def test_oracle(self):
        for n in (4, 6, 8):
            locks = {1: n-1}
            all_rows = {p for p in itertools.permutations(range(n)) if p[1] == n-1
                        and sorted((b-a)%n for a,b in zip(p,p[1:])) == list(range(1,n))}
            for edges in ({}, {n-2: 1}):
                expected = {p for p in all_rows if all((p[i+1]-p[i])%n==v for i,v in edges.items())}
                result = solve(n, locks, edges, "none", 10000, 300000)
                self.assertEqual({tuple(c["row"]) for c in result["candidates"]}, expected)
                self.assertEqual(result["status"], "exhausted")

    def test_budget_and_contradiction(self):
        self.assertEqual(solve(12, {}, {}, "none", 1, 1)["status"], "node_budget")
        self.assertEqual(solve(12, {0: 3, 11: 4}, {}, "full", 8, 100)["status"], "exhausted")
        self.assertEqual(solve(12, {}, {3: 4, 8: 4}, "full", 9, 100)["candidates"], [])
        self.assertEqual(solve(12, {0: 1}, {}, "none", 1, 10000)["status"], "quota")

    def test_orbit_and_form(self):
        for t in range(12):
            p, inv = form(BERG,"P",t), form(BERG,"I",t)
            self.assertEqual(p[0], t)
            self.assertEqual(inv[0], t)
            self.assertEqual(form(BERG,"R",t), p[::-1])
            self.assertEqual(form(BERG,"RI",t), inv[::-1])
            self.assertEqual(intervals(inv), [(-d)%12 for d in intervals(BERG)])
            for kind in ("P","I","R","RI"):
                self.assertEqual(orbit_key(form(BERG,kind,t),"full"),orbit_key(BERG,"full"))

    def test_grouped_locked_representatives(self):
        n = 6
        raw = [p for p in itertools.permutations(range(n)) if p[2] == 3
               and sorted((b-a)%n for a,b in zip(p,p[1:])) == list(range(1,n))]
        for group in ("T","TI","TR","full"):
            def independent_orbit(p):
                rows = [p]
                if group in ("TI","full"):
                    rows += [tuple(-x for x in p)]
                if group in ("TR","full"):
                    rows.extend(tuple(reversed(r)) for r in rows[:])
                return {tuple((x+t)%n for x in r) for r in rows for t in range(n)}
            expected = {min(independent_orbit(p)) for p in raw}
            result = solve(n,{2:3},{},group,1000,100000)
            candidates = result["candidates"]
            self.assertEqual(len(candidates),len(expected))
            self.assertEqual({tuple(c["class_key"]) for c in candidates},expected)
            for c in candidates:
                self.assertIn(tuple(c["row"]),raw)
                self.assertEqual(c["orbit_size"],len(independent_orbit(c["row"])))

    def test_wav_corruption_is_detected(self):
        from readback import verify
        with tempfile.TemporaryDirectory() as temp:
            for name in ("score.json","recipe.json","search.json","duet.mid"):
                shutil.copy(Path("examples/faultline")/name,temp)
            with wave.open("examples/faultline/duet.wav","rb") as original:
                with wave.open(str(Path(temp)/"duet.wav"),"wb") as silent:
                    silent.setparams(original.getparams())
                    silent.writeframes(b"\x00" * (original.getnframes()*4))
            with self.assertRaisesRegex(ValueError,"no measurable signal"):
                verify(temp)

    def test_recipe_and_search_mutations(self):
        from evidence.verify_mutations import MUTATIONS, run
        for change in MUTATIONS:
            with self.subTest(change=change):
                self.assertEqual(run(change)["exit"],2)

    def test_compare_uses_performed_register_and_preserves_candidate_numbers(self):
        from readback import decode_midi
        args = [sys.executable,"-B","quarry.py","compare","examples/faultline.json","--json"]
        result = subprocess.run(args,check=True,capture_output=True)
        choices = json.loads(result.stdout)["candidates"]
        self.assertEqual([x["pick"] for x in choices],list(range(1,9)))
        _,_,events = decode_midi(Path("examples/faultline/duet.mid"))
        first = [key for ch,t,d,key,v in events if ch==0][:12]
        self.assertEqual(choices[5]["midi"],first)
        self.assertEqual((choices[5]["span"],choices[5]["turns"],choices[5]["max_leap"]),(11,4,6))
        self.assertEqual((choices[6]["span"],choices[6]["turns"],choices[6]["max_leap"]),(17,5,8))
        selected = subprocess.run(args+["--part","lower","--section","3"],check=True,capture_output=True)
        lower = json.loads(selected.stdout)["candidates"][5]
        self.assertEqual(lower["midi"],[key for ch,t,d,key,v in events if ch==1][24:36])
        bad = subprocess.run(args+["--section","5"],capture_output=True)
        self.assertEqual(bad.returncode,2)

    def test_demo_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"take"
            args = [sys.executable,"-B","quarry.py","compose","examples/faultline.json",str(dest)]
            subprocess.run(args,check=True,capture_output=True)
            check = subprocess.run([sys.executable,"-B","quarry.py","verify",str(dest)],check=True,capture_output=True)
            report = json.loads(check.stdout)
            self.assertEqual(report["midi_notes"],96)
            self.assertEqual(report["pcm_notes"],96)
            self.assertLess(report["worst_cents"],10)
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)


if __name__ == "__main__":
    unittest.main()
