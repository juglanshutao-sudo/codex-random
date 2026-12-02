import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

import numpy as np

from decay import fft_peaks, pencil, signal, trial


class DecayTest(unittest.TestCase):
    def test_recovers_exact_noiseless_mode_parameters(self):
        t = np.arange(96) / 1000
        samples = signal(t, [177, 184], [7, 11], [0.3, 1.2])
        np.testing.assert_allclose(pencil(samples, 1000), [[177, 7], [184, 11]], atol=1e-3)

    def test_fft_refinement_of_well_separated_tones(self):
        t = np.arange(96) / 1000
        samples = signal(t, [101.35, 223.78], [0, 0], [0.4, 1.7])
        np.testing.assert_allclose(fft_peaks(samples, 1000), [101.35, 223.78], atol=0.1)

    def test_noise_realizes_target_snr_and_seed_is_repeatable(self):
        first = trial(9, (7, 11), 20, 58)
        self.assertEqual(first, trial(9, (7, 11), 20, 58))
        self.assertAlmostEqual(first["snr_db"], 20)

    def test_refinement_recovers_damping_with_fixed_true_frequencies(self):
        from decay import refine_decay

        t = np.arange(96) / 1000
        hz = [177, 184]
        samples = signal(t, hz, [7, 11], [0.3, 1.2])
        refined = refine_decay(samples, 1000, hz, [-45, 900])
        self.assertTrue(refined["converged"])
        np.testing.assert_allclose(refined["rates"], [7, 11], atol=0.001)
        self.assertLess(refined["residual_rms"], 1e-8)

    def test_report_conditions_damping_on_frequency_tolerance(self):
        from decay import summarize

        example = {"rates": [7, 11], "pencil_rates": [7, 12],
                   "fitted_decay": {"rates": [7, 11], "converged": True},
                   "within_frequency_tolerance": {"pencil": True, "hann": False, "rectangular": False}}
        outlier = dict(example, pencil_rates=[7, 111],
                       within_frequency_tolerance=dict(example["within_frequency_tolerance"], pencil=False))
        report = summarize([example, outlier])
        groups = report["damping"]
        self.assertEqual(groups["all_two_pencil_modes"]["mode_estimates"], 4)
        self.assertEqual(groups["all_two_pencil_modes"]["pencil_mae_per_s"], 25.25)
        self.assertEqual(groups["both_frequencies_within_tolerance"]["mode_estimates"], 2)
        self.assertEqual(groups["both_frequencies_within_tolerance"]["pencil_mae_per_s"], 0.5)

    def test_existing_output_blocks_entire_publication(self):
        from decay import run

        for kind in ("file", "directory", "dangling symlink"):
            with self.subTest(kind=kind), TemporaryDirectory(dir=".") as name:
                dest = Path(name)
                cells = dest / "cells.csv"
                cells.write_text("old cells", encoding="utf-8")
                summary = dest / "summary.json"
                if kind == "file":
                    summary.write_text("old summary", encoding="utf-8")
                elif kind == "directory":
                    summary.mkdir()
                else:
                    summary.symlink_to("missing")
                with self.assertRaises(FileExistsError):
                    run(dest)
                self.assertEqual(cells.read_text(encoding="utf-8"), "old cells")
                self.assertEqual({file.name for file in dest.iterdir()}, {"cells.csv", "summary.json"})
                cells.unlink()
                with self.assertRaisesRegex(FileExistsError, "summary.json"):
                    run(dest)
                self.assertEqual({file.name for file in dest.iterdir()}, {"summary.json"})
                if kind == "file":
                    self.assertEqual(summary.read_text(encoding="utf-8"), "old summary")
                elif kind == "directory":
                    self.assertTrue(summary.is_dir())
                else:
                    self.assertEqual(os.readlink(summary), "missing")

    def test_opt_in_comparison_file_is_also_protected(self):
        from decay import COMPARISON_NAME, run

        with TemporaryDirectory(dir=".") as name:
            dest = Path(name)
            comparison = dest / COMPARISON_NAME
            comparison.write_text("prior run", encoding="utf-8")
            with self.assertRaisesRegex(FileExistsError, COMPARISON_NAME):
                run(dest, compare_damping=True)
            self.assertEqual({file.name for file in dest.iterdir()}, {COMPARISON_NAME})
            self.assertEqual(comparison.read_text(encoding="utf-8"), "prior run")

    def test_publication_rolls_back_links_when_late_path_is_occupied(self):
        from decay import OUTPUTS, publish_outputs

        with TemporaryDirectory(dir=".") as name:
            dest = Path(name)
            staging = dest / "staging"
            staging.mkdir()
            for output in OUTPUTS:
                (staging / output).write_text("unpublished", encoding="utf-8")
            summary = dest / "summary.json"
            summary.symlink_to("missing")
            with self.assertRaises(FileExistsError):
                publish_outputs(staging, dest, OUTPUTS)
            self.assertEqual({file.name for file in dest.iterdir()}, {"summary.json", "staging"})
            self.assertEqual(os.readlink(summary), "missing")

    def test_publication_failure_removes_only_this_runs_links(self):
        from decay import OUTPUTS, publish_outputs

        with TemporaryDirectory(dir=".") as name:
            dest = Path(name)
            staging = dest / "staging"
            staging.mkdir()
            for output in OUTPUTS:
                (staging / output).write_text("unpublished", encoding="utf-8")

            original_link = os.link

            def fail_last(source, target):
                if target.name == "summary.json":
                    raise OSError("simulated I/O failure")
                original_link(source, target)

            with patch("decay.os.link", side_effect=fail_last):
                with self.assertRaisesRegex(OSError, "I/O failure"):
                    publish_outputs(staging, dest, OUTPUTS)
            self.assertEqual({file.name for file in dest.iterdir()}, {"staging"})

    def test_concurrent_publication_has_one_complete_winner(self):
        from decay import OUTPUTS, publish_outputs

        with TemporaryDirectory(dir=".") as name:
            dest = Path(name)
            barrier = Barrier(2)

            def writer(tag):
                with TemporaryDirectory(dir=dest) as staging_name:
                    staging = Path(staging_name)
                    for output in OUTPUTS:
                        (staging / output).write_text(tag, encoding="utf-8")
                    barrier.wait(timeout=3)
                    try:
                        publish_outputs(staging, dest, OUTPUTS)
                    except FileExistsError:
                        return None
                    return tag

            with ThreadPoolExecutor(max_workers=2) as pool:
                winners = [tag for tag in pool.map(writer, ("a", "b")) if tag is not None]
            self.assertEqual(len(winners), 1)
            self.assertEqual({file.name for file in dest.iterdir()}, set(OUTPUTS))
            self.assertEqual({(dest / out).read_text(encoding="utf-8") for out in OUTPUTS}, set(winners))

    def test_paired_comparison_uses_identical_trials_and_clips_to_fit_bounds(self):
        from decay import damping_comparison

        def row(raw, fitted, matched):
            return {
                "pencil_rates": raw, "rates": [10, 20],
                "fitted_decay": {"rates": fitted, "converged": True},
                "within_frequency_tolerance": {"pencil": matched},
            }

        report = damping_comparison([
            row([-100, 200], [10, 20], False),
            row([10, 22], [10, 26], True),
            {"pencil_rates": [10]},
        ], 672101)
        self.assertEqual(report["last_seed"], 672132)
        self.assertEqual(report["total_trials"], 3)
        pooled = report["all_two_pencil_modes"]
        self.assertEqual(pooled["mode_estimates"], 4)
        self.assertEqual(pooled["raw_mae_per_s"], 73)
        self.assertEqual(pooled["clipped_mae_per_s"], 18)
        self.assertEqual(pooled["refit_mae_per_s"], 1.5)
        self.assertEqual((pooled["refit_win_trials"], pooled["refit_loss_trials"]), (1, 1))
        matched = report["both_frequencies_within_tolerance"]
        self.assertEqual(matched["mode_estimates"], 2)
        self.assertEqual(matched["mean_refit_reduction_vs_clipped_per_s"], -2)

    def test_constant_and_incomplete_input(self):
        self.assertEqual(pencil(np.zeros(96), 1000), [])
        self.assertEqual(fft_peaks(np.zeros(96), 1000), [])
        with self.assertRaises(ValueError):
            pencil(np.zeros(3), 1000)
        with self.assertRaises(ValueError):
            fft_peaks([0, 1, np.nan, 0], 1000)


if __name__ == "__main__":
    unittest.main()
