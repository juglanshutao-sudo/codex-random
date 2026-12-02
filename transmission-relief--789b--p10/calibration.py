"""Piecewise optical density from repeated, dark-corrected wedge readings."""
import csv
from collections import defaultdict

import numpy as np


class Calibration:
    def __init__(self, table):
        readings = defaultdict(list)
        with open(table, newline="", encoding="utf-8-sig") as stream:
            rows = csv.DictReader(stream)
            required = {"thickness_mm", "signal", "dark", "open"}
            if not required.issubset(rows.fieldnames or []):
                raise ValueError("calibration needs thickness_mm,signal,dark,open")
            for line, row in enumerate(rows, start=2):
                try:
                    mm, signal, dark, blank = (float(row[k]) for k in
                                               ("thickness_mm", "signal", "dark", "open"))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"calibration line {line}: expected four numbers") from exc
                if not np.all(np.isfinite([mm, signal, dark, blank])) or not (
                        0.001 <= mm <= 100 and dark < signal <= blank):
                    raise ValueError(f"calibration line {line}: require 0.001–100 mm, dark < signal <= open")
                ratio = (signal - dark) / (blank - dark)
                if not 0 < ratio <= 1:
                    raise ValueError(f"calibration line {line}: unusable transmission")
                readings[mm].append(ratio)
        if len(readings) < 2:
            raise ValueError("need at least two distinct thickness steps")
        self.mm = np.array(sorted(readings))
        self.trans = np.array([np.median(readings[x]) for x in self.mm])
        if not (np.diff(self.trans) < 0).all():
            raise ValueError("transmission medians must decrease strictly; remeasure affected steps")
        self.density = -np.log(self.trans)
        self.readings = readings

    def thickness(self, target):
        return np.interp(-np.log(np.clip(target, self.trans[-1], self.trans[0])),
                         self.density, self.mm)

    def forward(self, mm):
        return np.exp(-np.interp(mm, self.mm, self.density))

    def description(self):
        return [{"mm": float(x), "transmission_median": float(t),
                 "ratios": self.readings[x]} for x, t in zip(self.mm, self.trans)]

    def leave_one_out(self):
        results = []
        for i in range(1, len(self.mm) - 1):
            active = np.arange(len(self.mm)) != i
            predicted = np.exp(-np.interp(self.mm[i], self.mm[active], self.density[active]))
            results.append({"mm":float(self.mm[i]), "observed":float(self.trans[i]),
                            "predicted":float(predicted), "error_pp":float(100*(predicted-self.trans[i]))})
        return results
