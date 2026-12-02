"""Run python -B -m unittest discover -s tests -v (Node 18+ required)."""
import itertools
import json
from pathlib import Path
import subprocess
import unittest

from risk import VOCAB, oracle

ROOT = Path(__file__).resolve().parents[1]


def run(args, **kwargs):
    return subprocess.run(["node", *args], cwd=ROOT, text=True, capture_output=True, **kwargs)


class ProofTests(unittest.TestCase):
    def test_complete_reference_space(self):
        cases = []
        for words in itertools.product(VOCAB, repeat=3):
            for length in (2, 3):
                for name in map("".join, itertools.product("ab", repeat=length)):
                    for rule in (50, 100):
                        cases.append([" ".join(words), name, rule, oracle(words, name, rule)])
        js = """
        const assert=require('node:assert/strict'), e=require('./engine');
        for(const [s,n,r,exists] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
          const data=e.prepare(s,n);
          for(const w of [0,1,2]){
            const p=e.compose(data,r,w);
            assert.equal(Boolean(p.lines),exists,JSON.stringify([s,n,r,w]));
            if(!exists)continue;
            assert.equal(p.lines.map(l=>l.mark).join(''),n.toUpperCase());
            let end=0;
            for(let i=0;i<p.lines.length;i++){
              const l=p.lines[i], orig=s.slice(l.start,l.end), rendered=l.before+l.mark+l.after;
              assert.ok(l.first>end); end=l.last;
              assert.equal(rendered.toLowerCase(),orig);
              assert.equal(s[l.markAt],l.mark.toLowerCase());
              if(i){
                const prev=p.lines[i-1], gap=prev.after+l.before;
                assert.ok(!gap.includes(l.mark.toLowerCase()));
                if(r===100)assert.ok(!gap.includes(prev.mark.toLowerCase()));
              }
            }
          }
        }
        """
        proc = run(["-e", js], input=json.dumps(cases))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(cases), 5184)

    def test_offset_and_repeat(self):
        source = "🌒 INK! ink? INK."
        p = run(["cli.js", "-", "K K", "--json", "--rule", "100", "--wings", "0"], input=source)
        self.assertEqual(p.returncode, 0, p.stderr)
        raw = json.loads(p.stdout)
        self.assertEqual([w["start"] for w in raw["words"]], [3, 8, 13])
        self.assertEqual([l["markAt"] for l in raw["poems"][0]["lines"]], [5, 10])

    def test_error_and_impossible(self):
        for args, source in [(["-", "!"], "ink"), (["-", "A"], "?!"), (["-", "A", "--wings", "9"], "ink"),
                             (["-", "A", "--rule", "1"], "ink"), (["missing.txt", "A"], "")]:
            p = run(["cli.js", *args], input=source)
            self.assertEqual(p.returncode, 2)
            self.assertTrue(p.stderr.strip())
        p = run(["cli.js", "-", "AZA", "--json"], input="a quiet bell")
        self.assertEqual(p.returncode, 1)
        for poem in json.loads(p.stdout)["poems"]:
            self.assertEqual((poem["failedAt"], poem["letter"]), (1, "Z"))

    def test_anchor_choices(self):
        from anchor_oracle import verify
        result=verify()
        self.assertEqual(result["cases"],5184)
        self.assertEqual(sum(i["extra_choices"] for i in result["by_rule"].values()),948)
        self.assertGreater(result["rejected"],0)

    def test_cli_anchor(self):
        for pin in ("3:3:1","1:0:0","1:1:2","0",":"):
            p=run(["cli.js","-","AB","--anchor",pin],input="a a b")
            self.assertEqual(p.returncode,2)
        p=run(["cli.js","-","AB","--anchor","1:2:1","--json"],input="a a b")
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["poems"][0]["lines"][0]["word"],2)
        bad=run(["cli.js","-","AB","--anchor","1:3:1"],input="a b a")
        self.assertEqual(bad.returncode,1)
        self.assertIn("With the selected anchor",bad.stdout)

    def test_fixture_and_two_names(self):
        demo = run(["cli.js", "examples/low-water.txt", "NIGHTFALL", "--wings", "2"])
        self.assertEqual(demo.returncode, 0)
        self.assertEqual(demo.stdout, (ROOT/"examples/nightfall.txt").read_text())
        second = run(["cli.js", "examples/low-water.txt", "MARINA", "--json"])
        self.assertEqual(second.returncode, 0)
        self.assertTrue(all("lines" in p for p in json.loads(second.stdout)["poems"]))


if __name__ == "__main__":
    unittest.main()
