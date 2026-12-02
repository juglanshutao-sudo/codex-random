import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import numpy as np

import patchkiln as pk


class MaskedFitTest(unittest.TestCase):
    def test_affine_sparse_signal_survives_irregular_mask(self):
        atoms = np.array([[-2., -1., 0., 1., 2., 3.],
                          [1., -1., 0., 1., -1., 0.]])
        signal = .4 + .1 * atoms[0]
        known = np.array([True, True, False, True, False, True])
        damaged = np.where(known, signal, 77.)
        recovered = pk.fit_patch(damaged, known, atoms, 1)
        np.testing.assert_allclose(recovered, signal, atol=1e-9)

    def test_restricted_atom_scale_does_not_change_selection(self):
        atoms = np.array([[1., 0., -1., 0., 3.], [200., -200., 10., 0., 0.]])
        known = np.array([True, True, True, False, False])
        signal = .6 + .1 * atoms[0]
        np.testing.assert_allclose(pk.fit_patch(signal, known, atoms, 1), signal, atol=1e-9)



class RestorationTest(unittest.TestCase):
    def setUp(self):
        self.x = (np.arange(81, dtype=float).reshape(9, 9) + 20) / 255
        self.m = np.zeros((9, 9), bool)
        self.m[2:7, 2:7] = True
        self.d = np.eye(9)

    def test_no_target_leakage_and_known_identical(self):
        a, diag = pk.restore(np.where(self.m, .05, self.x), self.m, self.d, 2)
        b, _ = pk.restore(np.where(self.m, .95, self.x), self.m, self.d, 2)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(a[~self.m], self.x[~self.m])
        self.assertGreater(diag['fallback_pixels'], 0)

    def test_empty_and_full_and_constant(self):
        np.testing.assert_array_equal(pk.restore(self.x, self.m & False, self.d, 2)[0], self.x)
        with self.assertRaisesRegex(ValueError, 'observed'):
            pk.restore(self.x, self.m | True, self.d, 2)
        result, _ = pk.restore(self.x * 0 + .4, self.m, self.d, 2)
        np.testing.assert_allclose(result, .4)
        _, stats = pk.restore(self.x * 0 + .4, self.m, self.d, 2)
        self.assertGreater(stats['intercept_only_patches'], 0)
        self.assertEqual(stats['model_patches'], 0)
        self.assertEqual(stats['patch_estimates'], stats['intercept_only_patches'])

    def test_observation_blend_cannot_see_hidden_values(self):
        a, first = pk.restore_adaptive(np.where(self.m, .02, self.x), self.m, self.d, 2)
        b, second = pk.restore_adaptive(np.where(self.m, .98, self.x), self.m, self.d, 2)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(a[~self.m], self.x[~self.m])
        self.assertEqual(first, second)
        self.assertGreater(first['validation_pixels'], 0)
        self.assertTrue(0 <= first['learned_weight'] <= 1)

    def test_dct_atom_count_and_norms(self):
        from benchmark import dct_atoms
        atoms = dct_atoms(5, 32)
        self.assertEqual(atoms.shape, (32, 25))
        np.testing.assert_allclose(atoms.mean(axis=1), 0, atol=1e-12)
        np.testing.assert_allclose(np.linalg.norm(atoms, axis=1), 1)

    def test_mismatched_mask_and_invalid_dictionary(self):
        with self.assertRaises(ValueError):
            pk.restore(self.x, self.m[:-1], self.d, 2)
        with self.assertRaises(ValueError):
            pk.restore(self.x, self.m, np.ones((2, 5)), 2)


ROOT = Path(__file__).resolve().parent


class FilesTest(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'patchkiln.py'), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_restore_reopen_matches_distributed_demo(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'result.png'
            args = (ROOT / 'evidence/damaged.png', ROOT / 'evidence/mask.png', ROOT / 'examples/model.npz', out)
            command = self.cli('restore', *args)
            self.assertEqual(command.returncode, 0, command.stderr)
            self.assertEqual(json.loads(command.stdout)['output_sha256'], pk.file_hash(out))
            np.testing.assert_array_equal(pk.read_image(out), pk.read_image(ROOT / 'evidence/restored.png'))

    def test_model_schema_checked_before_replacing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            model = tmp / 'bad.npz'
            pk.save_model(model, np.eye(9), dict(format=1, side=3, count=9))
            out = tmp / 'existing.png'
            out.write_bytes(b'sentinel')
            proc = self.cli('restore', ROOT / 'evidence/damaged.png', ROOT / 'evidence/mask.png', model, out)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(out.read_bytes(), b'sentinel')

    def test_two_atom_default_roundtrip_and_explicit_overshoot(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            model = root / 'two.npz'
            proc = self.cli('train', ROOT / 'examples/architecture.png', model,
                            '--side', 3, '--atoms', 2, '--samples', 120)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            args = ('restore', ROOT / 'evidence/damaged.png', ROOT / 'evidence/mask.png',
                    model, root / 'out.png')
            default = self.cli(*args)
            self.assertEqual(default.returncode, 0, default.stderr)
            first = (root / 'out.png').read_bytes()
            self.assertEqual(self.cli(*args, '--sparsity', 2).returncode, 0)
            self.assertEqual(first, (root / 'out.png').read_bytes())
            self.assertEqual(self.cli(*args, '--sparsity', 3).returncode, 2)
            self.assertEqual(first, (root / 'out.png').read_bytes())

    def test_invalid_mask(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'mask.png'
            Image.fromarray(np.array([[0, 127, 255]], dtype='uint8')).save(out)
            with self.assertRaisesRegex(ValueError, 'white=missing'):
                pk.read_mask(out)

    def test_small_training_roundtrip_and_constant_rejection(self):
        with tempfile.TemporaryDirectory() as temp:
            tiny = Path(temp) / 'small.npz'
            source = ROOT / 'examples/architecture.png'
            d, meta = pk.train(source, 3, 6, 80, 99)
            self.assertEqual(meta['train_sha256'], pk.file_hash(source))
            pk.save_model(tiny, d, meta)
            np.testing.assert_array_equal(d, pk.load_model(tiny)[0])
            blank = Path(temp) / 'blank.png'
            pk.save_png(np.zeros((10, 10)), blank)
            with self.assertRaisesRegex(ValueError, 'textured'):
                pk.train(blank, 3, 6, 80, 99)


if __name__ == '__main__':
    unittest.main()
