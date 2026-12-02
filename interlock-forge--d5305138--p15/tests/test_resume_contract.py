"""V3 frozen red probes: pending admission, exact split search, integrity."""
from pathlib import Path
import tempfile
import unittest
from interlock_forge.model import load_recipe
from interlock_forge.search import SearchSession

ROOT=Path(__file__).resolve().parents[1]

class ResumeCoreContract(unittest.TestCase):
    def test_state_budget_preserves_evaluated_pending_successor(self):
        r=load_recipe(ROOT/'examples/paired-slide.json')
        split=SearchSession(r,max_states=1);result=split.run()
        self.assertEqual(result['status'],'unknown');self.assertEqual(result['reason'],'state_budget')
        self.assertIsNotNone(split.tasks[0].pending)
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            p=Path(tmp)/'paused.ifc.gz';split.save(p);split=SearchSession.load(p,r)
            split.extend(add_states=99999);actual=split.run()
        continuous=SearchSession(r);expected=continuous.run()
        self.assertEqual(actual['moves'],expected['moves']);self.assertEqual(actual['metrics'],expected['metrics'])
        self.assertEqual(split.logical_state(),continuous.logical_state())

    def test_pause_inside_expansion_survives_new_object(self):
        r=load_recipe(ROOT/'examples/apprentice.json');mono=SearchSession(r);mono.run();split=SearchSession(r)
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            p=Path(tmp)/'paused.ifc.gz'
            for _ in range(1000):
                result=split.run(pause_after=1)
                if result['finished']:break
                split.save(p);split=SearchSession.load(p,r)
            else:self.fail('single-unit splitting did not terminate')
        self.assertEqual(split.logical_state(),mono.logical_state())

    def test_checksum_damage_and_repeat_save(self):
        r=load_recipe(ROOT/'examples/paired-slide.json');session=SearchSession(r);session.run(pause_after=2)
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            p=Path(tmp)/'a.gz';q=Path(tmp)/'b.gz';session.save(p);session.save(q);self.assertEqual(p.read_bytes(),q.read_bytes())
            data=bytearray(p.read_bytes());data[len(data)//2]^=1;q.write_bytes(data)
            with self.assertRaises(ValueError):SearchSession.load(q,r)
