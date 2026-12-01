"""Raster probe for the contact law, including a hairline at thumbnail size."""
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image


def main():
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "probe.svg"
        output = Path(tmp) / "probe.png"
        source.write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="180" height="90">
        <rect width="180" height="90" fill="#0c385e"/>
        <g fill="#eee9d4"><ellipse cx="67" cy="43" rx="38" ry="24" opacity=".53"/>
        <ellipse cx="108" cy="43" rx="38" ry="24" opacity=".53"/>
        <path d="M13 79H160" fill="none" stroke="#eee9d4" stroke-width="1.8"/></g></svg>''')
        subprocess.run(["inkscape", str(source), "-w", "90", "-o", str(output)], check=True,
                       capture_output=True)
        with Image.open(output) as im:
            gray = im.convert("L")
            values = [gray.getpixel((x,21)) for x in (4,26,44)]
            stem = max(gray.getpixel((20,y)) for y in (38,39,40))
        assert values[0] < values[1] < values[2] and stem > values[0]+65
        print(json.dumps({"bare_single_overlap_luma": values,"thin_stem_luma": stem,"width":90}))


if __name__ == "__main__":
    main()
