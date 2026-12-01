"""V3 teaching cases: compare an endpoint-only sampling grid with analytic extrema."""
import csv
import math
import sys
from geneva import Geneva, series, window_segments

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["slots","rpm","window_start_s","window_end_s","point_rows",
              "sample_min_omega_rad_s","segment_min_omega_rad_s","drive_segments","drive_s","wheel_delta_deg"])
for n, rpm, start, end in ((4,60,0,2),(6,30,-.4,2.8),(36,90,0,2/3)):
    model = Geneva(n, 80, rpm)
    rows = list(series(model, start, end, 1))
    segments = list(window_segments(model, start, end))
    drive = [r for r in segments if r["state"]=="drive"]
    out.writerow([n,rpm,start,end,len(rows),min(r["omega_rad_s"] for r in rows),
                  min(r["min_omega_rad_s"] for r in segments),len(drive),
                  sum(r["duration_s"] for r in drive), math.degrees(sum(r["wheel_delta_rad"] for r in segments))])
