"""Independent V0 edge sweep. Interval expansion/shrinkage for a symmetric beam."""
import json

stock, beam = 3.0, 0.16
radius = beam / 2
inside = (0.0, 2.84)
outside = (10.0, 13.16)
open_width = (inside[1] + radius) - (inside[0] - radius)
kept_width = (outside[1] - radius) - (outside[0] + radius)
assert abs(open_width - stock) < 1e-12
assert abs(kept_width - stock) < 1e-12
print(json.dumps({"stock_mm": stock, "full_kerf_mm": beam, "cut_slot_mm": round(open_width, 5),
                  "cut_tab_mm": round(kept_width, 5), "stock_fit_centerline_delta_mm": 0.16,
                  "two_cut_profiles_centerline_delta_mm": round(open_width-kept_width-(2.84-3.16),5)}, indent=2))
