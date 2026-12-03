"""Exercise archived CLI data and intentionally altered snapshots/timing."""
import contextlib
import copy
import io
import json
import random
import unittest
from pathlib import Path

from audit import audit, explain
from machine import Config, parse, simulate
from oracle import sequential


HERE = Path(__file__).resolve().parent


def archive(prog, regs, config):
    run = simulate(prog, regs, config)
    final, results = sequential(prog, regs)
    run["sequential_check"] = dict(final=final, results=results, matched=True)
    return json.loads(json.dumps(run))


class ArchiveTests(unittest.TestCase):
    def test_frozen_and_lineage(self):
        doc = json.loads((HERE/"evidence/same-register.json").read_text())
        sources = audit(doc)
        self.assertEqual(sources["I2"], [("R1","I1"),("R4",None)])
        self.assertEqual(sources["I4"], [("R1","I3"),("R2",None)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            explain(doc, "I2", sources)
        self.assertIn("operands 6, ready for unit 0", output.getvalue())
        with self.assertRaisesRegex(ValueError,"unknown producer"):
            explain(doc, "I12", sources)

    def test_archival_mutations(self):
        original = json.loads((HERE/"evidence/same-register.json").read_text())
        # Corrupt individual observations without changing the final registers.
        probes = [
            (["trace",7,"bus",0,"wrote"], True, "cycle 8.bus"),
            (["trace",2,"stations",1,"args",0],"I3","cycle 3.stations"),
            (["trace",7,"bus",0,"woke"], [], "cycle 8.bus"),
            (["trace",2,"owners","R1"], "I1", "cycle 3.owners"),
            (["trace",7,"eligible"], [], "cycle 8.eligible"),
            (["timing","I1","start"], 3, "timing.I1.finish"),
            (["trace",6,"regs","R7"], True, "cycle 7.regs.R7"),
            (["trace",6,"regs","R7"], 7.0, "cycle 7.regs.R7"),
            (["results","I2"], 11, "results.I2"),
        ]
        for path, replacement, error in probes:
            with self.subTest(path=path):
                doc = copy.deepcopy(original)
                node = doc
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = replacement
                with self.assertRaises(ValueError) as ctx:
                    audit(doc)
                self.assertIn(error, str(ctx.exception))

    def test_arbitration_certificate(self):
        prog, regs = parse((HERE/"examples/bus-duel.asm").read_text())
        doc = archive(prog, regs, Config(mul=2))
        audit(doc)
        # Change both winners' times; all per-instruction stage inequalities still hold.
        doc["timing"]["I1"]["write"], doc["timing"]["I2"]["write"] = 5, 4
        with self.assertRaisesRegex(ValueError,"cycle 4.write arbitration"):
            audit(doc)

    def test_seeded_and_zero(self):
        _, regs = parse(".init R0 -3\n.init R1 12")
        self.assertEqual(audit(archive([],regs,Config())), {})
        rng = random.Random(161603)
        for _ in range(180):
            code = [(rng.choice(["ADD","SUB","MUL"]), *rng.choices(list(regs)[:5], k=3))
                    for _ in range(rng.randrange(1,21))]
            config = Config(rng.randint(1,5),rng.randint(1,7),rng.randint(1,3),rng.randint(1,4))
            self.assertEqual(len(audit(archive(code,regs,config))), len(code))


if __name__ == "__main__":
    unittest.main(verbosity=2)
