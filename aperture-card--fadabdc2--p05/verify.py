"""Run black-box tests through Aperture Card and compare with SEP exact aperture sums."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import sep
from astropy.io import fits

ROOT = Path(__file__).resolve().parent
checks = []


def run(*args, status=0, mode="json"):
    command = [sys.executable, "-B", str(ROOT/"aperture_card.py"), *map(str, args), "--format", mode]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == status, (command, result.returncode, result.stderr)
    if status == 2:
        assert "Traceback" not in result.stderr, result.stderr
        return result.stderr
    return json.loads(result.stdout) if mode == "json" else result.stdout


def check(name, condition, detail=None):
    if not condition:
        raise AssertionError(f"{name}: {detail}")
    checks.append(dict(name=name, detail=detail))


def oracle(image, path, source, hdu=0):
    data = np.ascontiguousarray(image, dtype=np.float64)
    report = run(path, source, "--hdu", hdu)
    diffs = []
    for row in report["sources"]:
        x, y, r = row["x"], row["y"], row["radius"]
        flux, _, _ = sep.sum_circle(data, [x], [y], r, subpix=0)
        error = abs(row["raw_sum"] - float(flux[0]))
        diffs.append(error)
        assert math.isclose(row["raw_sum"], flux[0], rel_tol=1e-11, abs_tol=1e-8)
    return max(diffs)


def tests(m67=None):
    wfpc = ROOT/"examples/wfpc2.fits"
    locator = ROOT/"examples/wfpc2.csv"
    check("bundled WFPC2 bytes", hashlib.sha256(wfpc.read_bytes()).hexdigest() ==
          "ea06ee30b28f1ea2e8ca62c5289756763b7f41356d7fa3291dbc346e2ed34e94")
    wfpc_error = oracle(fits.getdata(wfpc, ext=1), wfpc, locator, 1)
    check("two real WFPC2 positions, including edge, against SEP", wfpc_error < 1e-8, wfpc_error)
    if m67:
        check("M67 photographic plate checksum", hashlib.sha256(m67.read_bytes()).hexdigest() ==
              "b213e11a44a23d09ff48a42165479d21ef63620531c917020b8ff6afb0997418")
        m67_error = oracle(fits.getdata(m67), m67, ROOT/"examples/m67.csv")
        check("three M67 apertures against SEP", m67_error < 1e-8, m67_error)
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        p = d/"image.fits"
        mask = np.zeros((35,40), dtype=np.uint8)
        image = np.full(mask.shape, 120., dtype=float)
        # A fully enclosed five-pixel PSF with a separately injected neighbor in the ring.
        image[15,14:17] += [30.,120.,50.]
        image[14,15] += 40.
        image[16,15] += 60.
        image[15,21] += 800.
        image[0,0] = np.nan
        mask[16,15] = 1

        def write(array):
            fits.HDUList([fits.PrimaryHDU(array), fits.ImageHDU(mask, name="DQ")]).writeto(p, overwrite=True)
        write(image)
        src = d/"sources.csv"
        src.write_text("id,x,y\nstar,15.25,14.8\n")
        row = run(p, src, "--pixels")["sources"][0]
        check("known injected 300 plus constant sky plus contaminant", abs(row["net_flux"]-300)<1e-10, row["net_flux"])
        check("neighbor rejected by clipped sky", row["sky_rejected"]==1 and row["sky_median"]==120)
        check("constant sky plus clipped neighbor has no direction",
              row["sky_direction"]["status"]=="measured" and row["sky_direction"]["direction_degrees"] is None)
        check("analytic complete circular area", abs(row["aperture_area"]["usable"]-math.pi*9)<1e-12)
        check("pixel ledger reconstructs raw signal", abs(sum(pix["raw_contribution"] or 0 for pix in row["pixels"])-row["raw_sum"])<1e-10)
        masked = run(p,src,"--mask-hdu",1)["sources"][0]
        check("one excluded aperture pixel removes only its observed stellar signal", abs(masked["net_flux"]-240)<1e-10 and abs(masked["aperture_area"]["masked"]-1)<1e-10)
        write(image+4000)
        shifted = run(p,src)["sources"][0]
        check("invariance to a +4000 sky pedestal", abs(row["net_flux"]-shifted["net_flux"])<1e-9)
        src.write_text("id,x,y\nstar,16.25,15.8\n")
        offset = run(p,src,"--origin",1)["sources"][0]
        check("FITS one-based positions agree",offset["net_flux"]==shifted["net_flux"] and offset["x"]==15.25)
        src.write_text("id,x,y\nedge,-0.5,0.25\noutside,-900,-300\n")
        clipped, absent = run(p,src,"--min-sky",1,status=1)["sources"]
        area = clipped["aperture_area"]
        check("edge loss and nonfinite input area accounted independently",
              area["off_image"]>0 and area["masked"]>0 and abs(sum(area[k] for k in ("usable","masked","off_image"))-area["nominal"])<1e-12)
        check("outside source produces missing photometry", absent["net_flux"] is None and "NO_APERTURE_DATA" in absent["flags"])
        check("one-sided edge ring withholds plane and direction",
              clipped["sky_direction"]["status"]=="insufficient_coverage" and "dx" not in clipped["sky_direction"])
        src.write_text("id,x,y\nstar,15,15\n")
        s = run(p,src,"--min-sky",999,status=1)["sources"][0]
        check("insufficient sky preserves measurable raw sum",s["raw_sum"] is not None and s["net_flux"] is None)
        check("CSV exports stable source and quality fields", next(csv.DictReader(io.StringIO(run(p,src,mode="csv"))))["id"]=="star")
        for malformed in ('star,12,"12', 'x' * 140000 + ',12,12'):
            src.write_text('id,x,y\n' + malformed)
            message = run(p, src, status=2)
            check("malformed CSV diagnostic identifies the physical line", str(src) + ":2:" in message)
        src.write_text("id,x,y\nstar,NaN,15\n")
        check("invalid center identified by CSV line", ":2:" in run(p,src,status=2))
        src.write_text("id,x,y\nstar,15,15\n")
        check("empty primary HDU has actionable error", "2-D image" in run(wfpc,src,status=2))
        check("out-of-range HDU has actionable error", "does not exist" in run(p,src,"--hdu",9,status=2))
        hdu=fits.PrimaryHDU(np.full((35,40),3,dtype=np.int16))
        hdu.data[15,15]=0
        hdu.header["BLANK"]=0
        hdu.header["BSCALE"]=2
        hdu.header["BZERO"]=100
        hdu.writeto(p,overwrite=True)
        scaled=run(p,src)["sources"][0]
        check("stored integer zero BLANK excluded before FITS scaling",scaled["sky_median"]==106 and abs(scaled["aperture_area"]["masked"]-1)<1e-10 and abs(scaled["net_flux"])<1e-10)
        damaged=d/"truncated.fits"
        damaged.write_bytes(p.read_bytes()[:3500])
        check("truncated image reported without traceback", bool(run(damaged,src,status=2)))

        src.write_text("id,x,y\nstar,15.25,14.8\n")
        yy, xx = np.indices(image.shape)
        gx, gy = 2., -1.25
        background = 900 + gx*(xx-15.25) + gy*(yy-14.8)
        injected = background.copy()
        injected[15,15] += 300.
        injected[10,19] += 1500.  # neighbor in the sky annulus
        mask[:]=0
        mask[(xx>20) & (yy>14) & (yy<18)] = 1  # uneven sky coverage
        mask[16,15] = 1  # uneven source footprint
        write(injected)
        sloped = run(p,src,"--mask-hdu",1)["sources"][0]
        direction = sloped["sky_direction"]
        check("known gradient recovered with asymmetric mask",
              direction["status"]=="gradient" and abs(direction["dx"]-gx)<1e-10 and abs(direction["dy"]-gy)<1e-10,
              [direction["dx"],direction["dy"]])
        expected_angle=math.degrees(math.atan2(gy,gx))%360
        check("direction angle uses array +x toward +y",
              abs(direction["direction_degrees"]-expected_angle)<1e-9, direction["direction_degrees"])
        alternate=sloped["net_flux"]-direction["plane_minus_median_background"]
        check("footprint-integrated sky change recovers injected source",
              abs(alternate-300)<1e-9, dict(median_flux=sloped["net_flux"],plane_flux=alternate))
        check("all retained sky centers assigned to a sector",sum(direction["sector_counts"])==sloped["sky_used"])
        write(900+np.random.default_rng(107).normal(0,2,image.shape))
        null = run(p,src)["sources"][0]["sky_direction"]
        check("fixed-seed uniform noisy sky stays below contrast threshold",null["status"]=="measured")
    repeat=json.loads(subprocess.check_output([sys.executable,"-B",str(ROOT/"evidence/repeat_kepler.py")],text=True))
    check("Kepler Q8 cadence selection and fixed-aperture repeatability",
          repeat["rows_total"]==100 and repeat["quality_zero"]==78 and
          abs(repeat["median_circle_over_optimal"]-0.8648656777862818)<1e-9 and
          194.8 < repeat["ratio_relative_mad_ppm"] < 195.1, repeat["ratio_relative_mad_ppm"])
    return dict(passed=len(checks), sep_version=sep.__version__, checks=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m67",type=Path, help="also test the original M6707HH.fits photographic plate")
    print(json.dumps(tests(parser.parse_args().m67), indent=2))
