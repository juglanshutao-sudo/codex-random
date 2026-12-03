"""Probe one NOAA cell using independent Decimal and GDAL oracles."""
import argparse
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "samples/D00158_MB_VR_MLLW_7of11.bag"
VALUE = Decimal("25.67462158203125")
CASES = ["25.6746215", "25.67462158203124999999999", str(VALUE),
         "25.67462158203125000000001", "25.6746216"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record-baseline", action="store_true")
    args = parser.parse_args()
    os.environ["GDAL_PAM_ENABLED"] = "NO"
    sample = f'BAG:"{SOURCE}":supergrid:2:3'
    value = subprocess.check_output(["gdallocationinfo","-valonly","-b","2",sample,"22","31"],text=True)
    # GDAL prints 15 digits by default; the exported float32 is exactly representable in float64.
    assert abs(Decimal(value.strip()) - VALUE) < Decimal("1e-13")
    results = []
    with tempfile.TemporaryDirectory() as td:
        for threshold in CASES:
            for block in (1, 17):
                output = Path(td)/str(len(results))
                cmd = [sys.executable, str(ROOT/"shoal.py"), str(SOURCE), "--layer", "fine-2-3",
                       "--bbox", "598550", "2798440", "598565", "2798460", "--threshold", threshold,
                       "--block", str(block), "--out", str(output)]
                subprocess.run(cmd, capture_output=True, text=True, check=True)
                with (output/"layers.csv").open() as f:
                    layer = next(csv.DictReader(f))
                with (output/"nodes.csv").open() as f:
                    nodes = list(csv.DictReader(f))
                assert layer["paired"]=="1" and Decimal(layer["uncertainty_min"])==VALUE
                hit = int(layer["over_threshold"])
                expected = int(VALUE > Decimal(threshold))
                assert hit == len(nodes) and all((n["row"],n["col"])==("8","22") for n in nodes)
                results.append(dict(threshold=threshold,block=block,source_uncertainty=str(VALUE),
                                    expected=expected,actual=hit,correct=(hit==expected)))
    print(json.dumps(dict(gdal_read=value.strip(),fine_grid="fine-2-3",native_row=8,native_col=22,
                          cases=results),indent=2))
    if not args.record_baseline:
        assert all(x["correct"] for x in results), "strict threshold regression"

if __name__=="__main__":
    main()
