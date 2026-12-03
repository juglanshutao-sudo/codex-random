"""Replay both CLI examples, independently reopen FITS, and try broken inputs."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from primary_fits import read_image, write_image
from cfits_check import read


def run(manifest, out, pixel, *, success=True):
    proc = subprocess.run([sys.executable, ROOT/"calibrate.py", manifest, out, "--pixel",
                           *map(str, pixel)], capture_output=True, text=True)
    assert (proc.returncode == 0) == success, proc.stderr
    return (proc.stdout if success else proc.stderr).strip()


def reopen_all(inputs, output):
    for path in (*sorted(inputs.glob("*.fits")), *sorted(output.glob("*.fits"))):
        array, bitpix = read(path)
        own, header = read_image(path)
        assert bitpix == header["BITPIX"]
        np.testing.assert_equal(array, own)
    for path in output.glob("*.fits"):
        assert read(path)[1] == (8 if path.name.endswith("mask.fits") else -64)
    print(f"CFITSIO cross-read {len(list(inputs.glob('*.fits')))} input and "
          f"{len(list(output.glob('*.fits')))} output FITS for {inputs.name}")


def truth_check(sample, output):
    truth = np.load(sample / "truth.npz")
    t = truth["aperture"]
    for i, factor in [(1, 1), (2, 2)]:
        prefix = f"science-{i:03d}"
        calibrated, _ = read(output / f"{prefix}-calibrated.fits")
        mask, _ = read(output / f"{prefix}-mask.fits")
        reference = factor * truth["science"]
        valid = mask == 0
        expected = np.zeros(mask.shape, dtype=np.uint8)
        expected[1, 1:7] = [15, 8, 14, 8, 16, 16]
        np.testing.assert_array_equal(mask, expected)
        assert np.all(np.isnan(calibrated[~valid]))
        error = np.max(abs(calibrated[valid] - reference[valid]))
        assert error < 1e-10
        measured = (calibrated - factor * truth["sky"])[t].sum()
        injected = (factor * truth["stars"])[t].sum()
        assert abs(measured - injected) < 1e-9
        print(f"{prefix}: valid={valid.sum()} masked={(~valid).sum()} max_abs_error={error:.3g} "
              f"aperture_n={t.sum()} measured={measured:.12f} truth={injected:.12f}")
    bias = read(output/"master-bias.fits")[0]
    dark = read(output/"dark-rate.fits")[0]
    flat = read(output/"normalized-flat.fits")[0]
    for array, key in ((bias, "bias"), (dark, "rate"), (flat, "flat")):
        valid = np.isfinite(array)
        assert np.max(abs(array[valid] - truth[key][valid])) < 1e-10
    # Explicit double subtraction: dark still contains bias and is scaled as dark rate.
    wrong_rate = np.median([read(sample / f"dark-{i}.fits")[0]/exp
                            for i, exp in enumerate([10,20,35], 1)], axis=0)
    wrong = (read(sample/"science-1.fits")[0] - bias - 20*wrong_rate) / flat
    wrong_error = abs(wrong[t] - truth["science"][t]).mean()
    print(f"double-bias baseline: aperture mean absolute pixel error={wrong_error:.6f} ADU")
    assert wrong_error > 30


def failures(sample, workspace):
    base = json.loads((sample/"manifest.json").read_text())
    copy = workspace/"broken"
    shutil.copytree(sample, copy)
    for name in ["zero dark exposure", "mismatched geometry", "all-invalid flat", "bad probe"]:
        cfg = json.loads(json.dumps(base))
        probe = (0, 0)
        if name == "zero dark exposure":
            cfg["dark"][0]["exposure_s"] = 0
        elif name == "mismatched geometry":
            write_image(copy/"tiny.fits", np.ones((2,3)))
            cfg["bias"][0]["path"] = "tiny.fits"
        elif name == "all-invalid flat":
            write_image(copy/"saturated.fits", np.full((24,32), 65535))
            cfg["flat"][0]["path"] = "saturated.fits"
        else:
            probe = (32, 0)
        manifest = copy/"test.json"
        manifest.write_text(json.dumps(cfg))
        out = workspace/"must-not-publish"
        message = run(manifest, out, probe, success=False)
        assert not out.exists() and not list(workspace.glob(".ccd-stage-*"))
        print(f"rejected {name}: " + message.replace(str(workspace), "<tmp>"))
    coded = np.array([[-3, -2, 0, 1]])
    test = workspace/"scaled.fits"
    write_image(test, coded, bitpix=16, metadata={"BSCALE":2.5, "BZERO":100, "BLANK":-3})
    for array in [read(test)[0], read_image(test)[0]]:
        np.testing.assert_equal(array, [[np.nan, 95, 100, 102.5]])
    print("BSCALE=2.5 BZERO=100 integer BLANK=-3 verified through two readers")


def main():
    with tempfile.TemporaryDirectory(prefix="detector-check-") as work:
        workspace = Path(work)
        for label, pixel in [("synthetic", (18,12)), ("palomar", (33,32))]:
            sample = ROOT/"examples"/label
            out = workspace/label
            print(run(sample/"manifest.json", out, pixel))
            reopen_all(sample, out)
            for path in out.iterdir():
                assert path.read_bytes() == (ROOT/"evidence"/label/path.name).read_bytes(), path
            if label == "synthetic":
                truth_check(sample, out)
                failures(sample, workspace)
            else:
                record = json.loads((out/"record.json").read_text())
                probe = record["products"][0]["probe"]
                raw = read(sample/"science-037.fits")[0]
                b = read(out/"master-bias.fits")[0]
                r = read(out/"dark-rate.fits")[0]
                f = read(out/"normalized-flat.fits")[0]
                image = read(out/"science-001-calibrated.fits")[0]
                y, x = 32, 33
                rebuilt = (raw[y,x] - b[y,x] - 300.062*r[y,x]) / f[y,x]
                assert abs(rebuilt - image[y,x]) < 1e-10
                print("Palomar probe", json.dumps(probe), "recomputed =", rebuilt)
        print("Both distributions reproduced byte-for-byte.")


if __name__ == "__main__":
    main()
