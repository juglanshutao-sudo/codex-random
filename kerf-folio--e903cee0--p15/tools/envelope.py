"""Deterministic boundary sweep of valid sheet records, including submillimetre stock."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from drawing import coupon,pair
from inspect_sheet import inspect
from record import validate,selection

count = 0
minimum = {}
for stock in (.2, 1.5, 3, 10, 30):
    for fraction in (0, .2, .6, 1):
        kerf = round((stock-.125)*fraction, 6)
        for teeth in (3,7,21):
            r = validate(dict(schema="kerf-folio/1",unit="mm",stock_mm=stock,kerf_mm=kerf,
                              step_mm=.001,count=teeth,machine="virtual",material="virtual",source="sweep",
                              observations=[],selection=None))
            reports = [inspect(r,coupon(r))]
            r["observations"].append(dict(slot=teeth//2+1,fit="snug",source="modeled",opening_mm=stock))
            r["selection"]=selection(r,1)
            reports.append(inspect(r,pair(r,stock)))
            for report in reports:
                count += 1
                for key in ("beam_to_page_mm","remaining_web_mm","engraving_clearance_mm","between_cut_bands_mm"):
                    if key in report:
                        minimum[key]=min(minimum.get(key,float("inf")),report[key])
print("Validated",count,"exported geometries (comb plus pair for each valid record).")
for key,value in minimum.items():
    print(f"Minimum {key} = {value:.6f}")
