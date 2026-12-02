"""Compare a boundary integral on every frozen input and an oblique reflected copy."""
from fractions import Fraction as F
import json
from pathlib import Path

from boundary_check import measure
from geometry import read_contours
from study import cases


def run():
    previous = json.loads((Path(__file__).parent / "evidence/study.json").read_text())
    rows = []
    for (name, _, raw), saved in zip(cases(), previous["results"], strict=True):
        contours = read_contours({"contours": raw})
        assert name == saved["case"] and raw == saved["contours"]
        reference = saved["exact"]["area_by_winding"]
        direct = measure(contours)
        # The affine map has determinant -5/6. Translation must not change areas.
        oblique = [[(x + F(1, 2)*y + 7, -F(1, 3)*x - y - 4)
                    for x, y in path] for path in contours]
        reflected = measure(oblique)
        expected = {str(-int(k)): str(F(value)*F(5, 6)) for k, value in reference.items()}
        if direct["area_by_winding"] != reference or reflected["area_by_winding"] != expected:
            raise ArithmeticError(f"class area mismatch for {name}")
        rows.append({"case": name, "original": direct, "oblique": reflected})
    return {"cases": len(rows), "determinant": "-5/6", "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
