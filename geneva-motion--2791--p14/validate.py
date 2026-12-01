"""Measured numerical residuals from a deterministic phase/geometry sweep."""
import csv
import math
import sys
from geneva import Geneva

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["slots","center_mm","rpm","drive_points","step_err_rad","cross_err_mm",
              "max_fd_omega_err_rad_s","max_fd_alpha_err_rad_s2"])
for n in (3,4,5,6,8,12,36):
    for c, rpm in ((20,12), (80,60), (160,120)):
        m = Geneva(n,c,rpm)
        err = [0.0]*4
        for cycle in range(-2, 3):
            for j in range(1, 100):
                t = (cycle+m.moving_fraction*j/100)*m.period
                h = m.period*2e-6
                row = m.at(t)
                psi = math.pi + m.half_step + row["slot"]*m.step + row["wheel_rad"]
                lo, hi = m.at(t-h), m.at(t+h)
                errors = (m.at(t+m.period)["wheel_rad"]-row["wheel_rad"]+m.step,
                          (row["pin_x_mm"]-c)*math.sin(psi)-row["pin_y_mm"]*math.cos(psi),
                          (hi["wheel_rad"]-lo["wheel_rad"])/(2*h)-row["omega_rad_s"],
                          (hi["omega_rad_s"]-lo["omega_rad_s"])/(2*h)-row["alpha_rad_s2"])
                err = [max(old,abs(new)) for old,new in zip(err,errors)]
        out.writerow([n,c,rpm,495,*[f"{e:.10g}" for e in err]])
        assert all(e < lim for e,lim in zip(err, (1e-11,1e-10,1e-6,1e-4))), err
