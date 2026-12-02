"""Generate the synthetic 32-piece metric practice inventory used in the examples."""
from decimal import Decimal
import json

sizes = ([Decimal("1.005")] + [Decimal(1) + Decimal(i) / 100 for i in range(1, 10)]
         + [Decimal(1) + Decimal(i) / 10 for i in range(1, 10)]
         + list(range(1, 10)) + [10, 20, 30, 60])
cfg = dict(center_mm="100", angle_deg="12.345", center_bound_nm=1200,
           joint_bound_nm=12, max_blocks=4)
cfg["inventory"] = [dict(id=f"G{i:02d}", mm=str(size), qty=1, bound_nm=80)
                    for i, size in enumerate(sizes, 1)]
print(json.dumps(cfg, indent=2, ensure_ascii=False))
