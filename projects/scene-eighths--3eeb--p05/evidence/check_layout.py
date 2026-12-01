"""Sweep every page position and a range of dialogue lengths through the final layout."""
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_eighths import CAPACITY, build

checks = 0
max_error = Fraction(0)
for lead in range(1, CAPACITY+1):
    for lines in (1, 2, 4, 7, 14, 47, 52, 53, 54, 55, 56, 57, 71, 113):
        source = ("EXT. A #A#\n\n" + "a.\n"*lead + "\nINT. B #B#\n\nBEA\n(hushed)\n"
                  + "\n".join(f"word {i}" for i in range(lines)))
        report, pages = build(source)
        physical = report["physical_pages"]
        assert report["scene_rows"] + report["unassigned_printed_rows"] + report["unused_page_rows"] == physical*56
        assert all(1 <= len(page) <= 56 for page in pages)
        scene = report["scenes"][1]
        first_page = scene["spans"][0][0]-1
        assert any(r.kind == "speech" and r.scene == "B" for r in pages[first_page])
        words = [r.text.strip() for p in pages for r in p if r.kind == "speech"]
        assert words == [f"word {i}" for i in range(lines)]
        for item in report["scenes"]:
            error = Fraction(item["quantization_error_pages"])
            assert abs(error) <= Fraction(1,128)
            max_error = max(max_error, abs(error))
        checks += 1
print(f"{checks} end-to-end layouts; maximum absolute 1/64-page rounding error: {max_error} page")
