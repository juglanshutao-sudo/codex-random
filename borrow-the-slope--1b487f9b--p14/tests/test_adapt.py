"""Short, fixed-budget checks for the transfer runner."""
import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adapt import Adapter
from slope import Learner, greedy, move, rollout

SOURCES = ROOT / "examples"
PREFIX = "FDEEP-1B487F9B-P14-R1"

class TestAdapter(unittest.TestCase):
    def test_initialisation_and_paired_streams(self):
        original = (SOURCES / "SARSA.11.json").read_bytes()
        warm = Adapter.start(11, "warm", SOURCES)
        cold = Adapter.start(11, "cold", SOURCES)
        expected = random.Random(f"{PREFIX}|11|0|start").uniform(-.6, -.4)
        source = Learner.load(SOURCES / "SARSA.11.json")
        self.assertEqual(warm.learner.weights, source.weights)
        self.assertEqual(cold.learner.weights, {})
        for actor in (warm,cold):
            self.assertEqual((actor.episode,actor.episode_steps,actor.steps), (0,0,0))
            self.assertEqual(actor.state, (expected,0.))
            self.assertEqual(actor.learner.history, [])
            rng=random.Random(f"{PREFIX}|11|0|explore")
            q=actor.learner.values(actor.learner.tiles(actor.state))
            action=rng.randrange(3) if rng.random()<.05 else greedy(q)
            self.assertEqual(actor.action, action)
            self.assertEqual(actor.rng.getstate(), rng.getstate())
            self.assertEqual(actor.advance(0).steps,0)
        warm.advance(3)
        self.assertEqual((SOURCES / "SARSA.11.json").read_bytes(), original)

    def test_reference_short_path(self):
        expected=Learner.load(SOURCES / "SARSA.29.json")
        runner=Adapter.start(29,"warm",SOURCES)
        rng=random.Random(f"{PREFIX}|29|0|explore")
        def select(values):
            return rng.randrange(3) if rng.random()<.05 else greedy(values)
        s=(random.Random(f"{PREFIX}|29|0|start").uniform(-.6,-.4),0.)
        action=select(expected.values(expected.tiles(s)))
        for _ in range(73):
            ids=expected.tiles(s)
            q=expected.values(ids)[action]
            s=move(s,action,"headwind")
            nxt=expected.values(expected.tiles(s))
            a2=select(nxt)
            change=(.4/expected.layers)*(-1+nxt[a2]-q)
            for i in ids:
                expected.weights.setdefault(i,[0.,0.,0.])[action]+=change
            action=a2
        runner.advance(73)
        self.assertEqual((runner.state,runner.action,runner.rng.getstate()),(s,action,rng.getstate()))
        self.assertEqual(runner.learner.weights,expected.weights)

    def test_exact_resume_mid_episode_and_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            for mode in ("warm","cold"):
                full=Adapter.start(11,mode,SOURCES).advance(227)
                chunk=Adapter.start(11,mode,SOURCES)
                saved=Path(d)/'saved.json'
                for additional in (73,126,1,27):
                    chunk.advance(additional).save(saved)
                    chunk=Adapter.load(saved)
                self.assertEqual((chunk.steps,chunk.episode),(227,full.episode))
                chunk.save(saved)
                comparison=Path(d)/'direct.json'
                full.save(comparison)
                self.assertEqual(saved.read_bytes(),comparison.read_bytes())

    def test_terminal_vs_truncation(self):
        a=Adapter.start(11,"cold",SOURCES)
        a.state=(.499,.06)
        a.action=2
        with patch.object(a.learner,"update",wraps=a.learner.update) as update:
            a.advance(1)
            self.assertIs(update.call_args.args[-1],True)
        self.assertEqual((a.episode,a.episode_steps,a.steps),(1,0,1))
        a=Adapter.start(47,"cold",SOURCES)
        a.advance(199)
        self.assertEqual((a.episode,a.episode_steps),(0,199))
        with patch.object(a.learner,"update",wraps=a.learner.update) as update:
            a.advance(1)
            self.assertIs(update.call_args.args[-1],False)
        start=random.Random(f"{PREFIX}|47|1|start").uniform(-.6,-.4)
        self.assertEqual((a.episode,a.episode_steps,a.steps,a.state),(1,0,200,(start,0.)))

    def test_atomic_failure_and_bad_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            cp=Path(d)/'checkpoint.json'
            a=Adapter.start(11,"cold",SOURCES).advance(4)
            a.save(cp)
            original=cp.read_bytes()
            with patch("adapt.os.replace",side_effect=OSError("simulated interrupted write")):
                with self.assertRaises(OSError):
                    a.advance(1).save(cp)
            self.assertEqual(cp.read_bytes(),original)
            self.assertEqual(list(Path(d).iterdir()),[cp])
            for key, value in [("steps",99),("weights",[]),("rng_state",[3,[],None]),("action",9),("state",[float("nan"),0.])]:
                payload=json.loads(original)
                payload[key]=value
                cp.write_text(json.dumps(payload))
                with self.subTest(key=key),self.assertRaisesRegex(ValueError,"检查点"):
                    Adapter.load(cp)
            with self.assertRaises(ValueError):
                a.advance(-1)

    def test_cli_and_trace_columns(self):
        with tempfile.TemporaryDirectory() as d:
            cp=Path(d)/'model.json'
            dest=Path(d)/'trace.csv'
            def run(*args):
                return subprocess.run([sys.executable,"-B",str(ROOT/"adapt.py"),*map(str,args)],
                                      check=True,capture_output=True,text=True,cwd=d)
            run("train","--seed",11,"--init","warm","--steps",73,"--out",cp)
            run("resume",cp,"--steps",3,"--out",cp)
            run("trace",cp,"--start=-0.5","--csv",dest)
            loaded=Adapter.load(cp)
            self.assertEqual(loaded.steps,76)
            expected=rollout(loaded.learner,-.5,"headwind")
            with dest.open() as f:
                reader=csv.DictReader(f)
                self.assertEqual(reader.fieldnames,list(expected[0]))
                self.assertEqual(list(reader),[{k:str(v) for k,v in r.items()} for r in expected])

if __name__=="__main__":
    unittest.main()
