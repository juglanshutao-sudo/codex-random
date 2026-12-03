"""Replay the published teaching notebook's arithmetic, independently of the CLI."""
import csv
import json
from pathlib import Path
from statistics import fmean, linear_regression

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "samples/creek2010"


def calibration(stock_g_L=10., increment_scale=1.):
    with (SAMPLE / "SD_cal.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["Conductivity (microSiemens/cm)"]]
    x = [float(r["Conductivity (microSiemens/cm)"]) for r in rows]
    added_ml = [float(r["Calibration solution added (ml)"]) * increment_scale for r in rows]
    # The raw spreadsheet and executed notebook code agree on 10 g/L and 500 mL.
    y = [stock_g_L * volume / ((500 + volume) / 1000) for volume in added_ml]
    fit = linear_regression(x, y)
    residual = sum((obs - (fit.slope * ec + fit.intercept)) ** 2 for obs, ec in zip(y, x))
    return dict(points=len(x), slope=fit.slope, intercept=fit.intercept,
                r_squared=1 - residual / sum((obs - fmean(y)) ** 2 for obs in y))


def replay():
    fit = calibration()
    with (SAMPLE / "SD_data.csv").open() as stream:
        xy = [(float(r["Time (s)"]), float(r["ECT (uS/cm)"])) for r in csv.DictReader(stream)]
    background = fmean(ec for t, ec in xy[:150])
    dose = sum((ec - background) * fit["slope"] * (t - prior[0])
               for prior, (t, ec) in zip(xy, xy[1:]) if 190 < t < 700)
    return dict(calibration=fit, alternative_table_calibration=calibration(10.1, 1.1),
                samples=len(xy), background_uS_cm=background,
                notebook_area_mg_s_L=dose, notebook_Q_m3_s=100_000 / dose,
                notebook_printed_m3_s=11.9)


if __name__ == "__main__":
    result = replay()
    assert round(result["notebook_Q_m3_s"], 1) == result["notebook_printed_m3_s"]
    print(json.dumps(result, indent=2))
