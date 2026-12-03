"""Test held-out dark prediction using independent CFITSIO and injected residuals."""
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np
from verify import ROOT, run
from primary_fits import write_image
from cfits_check import read


def real_check(out):
    inputs = ROOT/"examples/dark-checks"
    print(run(inputs/"manifest.json",out,(33,32)))
    report = json.loads((out/"dark-validation.json").read_text())
    config = json.loads((inputs/"manifest.json").read_text())
    bias = np.median([read(inputs/item["path"])[0] for item in config["bias"]], axis=0)
    rate = np.median([(read(inputs/item["path"])[0] - bias)/item["exposure_s"]
                      for item in config["dark"]], axis=0)
    for item in report:
        raw = read(inputs/item["source"])[0]
        expected = raw - bias - rate*item["exposure_s"]
        observed, bitpix = read(out/item["residual_fits"])
        np.testing.assert_equal(observed, expected)
        assert bitpix == -64 and item["valid"] == 4096
        assert item["bias_only"]["median_adu"] == np.median(raw-bias)
        assert item["bias_and_scaled_dark"]["median_adu"] == np.median(expected)
        print(f"{item['exposure_s']:g} s: median bias-only {np.median(raw-bias):.3f}; "
              f"bias plus dark {np.median(expected):.3f} ADU; all 4096 residual pixels match.")
    stored = ROOT/"evidence/dark-validation"
    for p in stored.iterdir():
        assert (out/p.name).read_bytes()==p.read_bytes()
    for p in (ROOT/"evidence/palomar").glob("*.fits"):
        assert (out/p.name).read_bytes()==p.read_bytes()
    print("All six Palomar V1 FITS match after holding out two unrelated dark observations.")


def synthetic_check(work):
    test = work/"synthetic"
    shutil.copytree(ROOT/"examples/synthetic",test)
    config = json.loads((test/"manifest.json").read_text())
    truth = np.load(test/"truth.npz")
    injected = np.full(truth["rate"].shape, 7.0)
    injected[:,10] = -3.0
    sample = truth["bias"] + truth["rate"]*13 + injected
    sample[0,1] = 60000
    write_image(test/"unseen.fits", sample, metadata={"EXPTIME":13})
    config["check_dark"] = [{"path":"unseen.fits", "exposure_s":13}]
    extended = test/"extended.json"
    extended.write_text(json.dumps(config))
    out = work/"out-synthetic"
    run(extended,out,(0,0))
    result = json.loads((out/"dark-validation.json").read_text())[0]
    residual, _ = read(out/result["residual_fits"])
    good = np.ones(sample.shape, dtype=bool)
    good[0,1] = good[1,1] = good[1,3] = False
    np.testing.assert_equal(np.isfinite(residual), good)
    np.testing.assert_allclose(residual[good], injected[good], rtol=0, atol=1e-12)
    assert result["invalid"] == 3 and abs(result["bias_and_scaled_dark"]["median_adu"] - 7) < 1e-12
    print("Synthetic: recovered 7 ADU offset and -3 ADU column. Three invalid pixels are NaN.")
    shutil.copyfile(test/"dark-1.fits", test/"renamed-dark.fits")
    config["check_dark"] = [{"path":"renamed-dark.fits", "exposure_s":10}]
    extended.write_text(json.dumps(config))
    rejected = work/"rejected"
    message = run(extended,rejected,(0,0),success=False)
    assert "holdout repeats" in message and not rejected.exists()
    print("Byte-identical training frame under a different name rejected; no output directory.")


def main():
    with tempfile.TemporaryDirectory(prefix="dark-validation-") as temp:
        work = Path(temp)
        real_check(work/"real")
        synthetic_check(work)


if __name__ == "__main__":
    main()
