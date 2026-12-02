"""Independent analytical fixtures and command-line contract checks."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from conduction import Wall, run

BASE = dict(name='demo', layers=[[.2,2],[.75,8]],faces=[0,.2,.75],temperatures=[70,16],refinements=0)
ROOT = Path(__file__).resolve().parent


class Numerics(unittest.TestCase):
    def solve(self, method='harmonic', **changes):
        w=Wall.from_record(dict(BASE,**changes))
        row,c,f=run(w,w.edges,method)
        return row,list(c),list(f)

    def test_unequal_materials(self):
        # Independent series circuit: 0.1 + 0.06875 = 0.16875; q = 320.
        row,cells,faces=self.solve()
        self.assertAlmostEqual(row['q_left'],320)
        for sample, expected in zip(cells,(54,27)):
            self.assertAlmostEqual(sample[2],expected)
        for face in faces:
            self.assertAlmostEqual(face[-1],320)

    def test_two_cell_arithmetic(self):
        row,cells,faces=self.solve('arithmetic',layers=[[.5,1],[1,3]],faces=[0,.5,1],temperatures=[7,0])
        # Boundary resistances 1/4, 1/12; face resistance 1/4.
        self.assertAlmostEqual(row['q_left'],12)
        self.assertAlmostEqual(cells[0][2],4)
        self.assertAlmostEqual(cells[1][2],1)
        self.assertAlmostEqual(row['q_reference'],10.5)

    def test_single_cell_and_constant_state(self):
        row,cells,_=self.solve(layers=[[.75,2]],faces=[0,.75])
        self.assertAlmostEqual(row['q_left'],144)
        self.assertAlmostEqual(cells[0][2],43)
        zero,_,_=self.solve(temperatures=[1e9,1e9])
        self.assertEqual(zero['max_balance'],0)
        self.assertIsNone(zero['rel_flux_error'])

    def test_jump_at_midpoint_goes_right(self):
        _,cells,_=self.solve(layers=[[.375,1],[.75,8]],faces=[0,.75])
        self.assertEqual(cells[0][1],8)
        self.assertGreater(abs(cells[0][2]-cells[0][3]),1)

    def test_fitting_preserves_original_cells_and_material_boundaries(self):
        w = Wall.from_record(dict(BASE, layers=[[.2,2],[.3,1],[.75,8]], faces=[0,.5,.75],
                                  mesh_policy='fit-interfaces',refinements=1))
        meshes = list(w.meshes())
        self.assertEqual(meshes[0][1],(0,.2,.3,.5,.75))
        self.assertEqual(meshes[1][1],(0,.2,.25,.3,.5,.625,.75))
        r,_,_ = run(w,meshes[0][1],'harmonic')
        self.assertEqual(r['missed_layers'],0)
        self.assertAlmostEqual(r['q_left'],54/(.2/2+.1+.45/8))
        self.assertAlmostEqual(r['material_flux_error'],0)

    def test_error_decomposition_for_missing_barrier(self):
        r,_,_=self.solve(layers=[[.41,100],[.44,.1],[1,100]],
                         faces=[0,.25,.5,.75,1],temperatures=[100,0])
        self.assertEqual(r['missed_layers'],1)
        self.assertAlmostEqual(r['q_mesh_material'],10000.)
        self.assertAlmostEqual(r['q_reference'],100/(.97/100+.03/.1))
        self.assertAlmostEqual(r['material_flux_error'],r['flux_error'])
        self.assertAlmostEqual(r['face_rule_flux_error'],0.)

    def test_decimal_refinement_does_not_duplicate_interface(self):
        wall = Wall.from_record(dict(BASE, layers=[[.12, 2], [.45, 3], [.52, 4], [1.1, 5]],
                                     faces=[0, .01, .2, .7, 1.1], refinements=2,
                                     mesh_policy="fit-interfaces"))
        for level, edges in wall.meshes():
            row, _, _ = run(wall, edges, "harmonic")
            self.assertEqual(row["missed_layers"], 0)
            self.assertLess(row["rel_flux_error"], 1e-10)
            self.assertIn(.45, edges)

    def test_invalid(self):
        for change in [dict(faces=[0,0,.75]),dict(layers=[[.75,-3]]),
                       dict(temperatures=[float('inf'),1]),dict(refinements=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.solve(**change)


class Cli(unittest.TestCase):
    def test_invalid_persisted_balance_is_rejected(self):
        for value in ("nan", "-0.1", "inf"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp:
                with (ROOT / "results/study/summary.csv").open() as stream:
                    rows = list(csv.DictReader(stream))
                rows[-1]["scaled_balance"] = value
                with (Path(tmp) / "summary.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows(rows)
                result = subprocess.run([sys.executable, str(ROOT / "analyze.py"), tmp],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("scaled_balance", result.stderr)

    def test_export_reopen_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder); config=p/'wall.json'; out=p/'export'
            config.write_text(json.dumps({'schema':'mesh-heat/1','cases':[BASE]}))
            cmd=[sys.executable,'-B',str(ROOT/'mesh_heat.py'),str(config),'--out',str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            with (out/'faces.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual(len(rows),6)
            self.assertAlmostEqual(float(rows[-1]['flux_W_per_m2']),320)
            self.assertEqual(json.loads((out/'input.json').read_text())['cases'],[BASE])
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(len(list(out.glob('*'))),4)


if __name__ == '__main__':
    unittest.main()
