"""Small V0 experiment independent of the compiler. Requires Inkscape and Pillow."""
from io import BytesIO
import xml.etree.ElementTree as ET
import subprocess
from PIL import Image

svg = b"""<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
<defs><clipPath id="shield"><path d="M0 0H100L50 100Z"/></clipPath>
<clipPath id="part"><rect width="50" height="100"/></clipPath></defs>
<g clip-path="url(#shield)"><rect width="100" height="100" fill="navy"/>
<g clip-path="url(#part)"><g transform="translate(56 40) scale(-1 1)">
<path data-line="5" d="M0 0H40L0 55Z" fill="gold"/></g></g></g></svg>"""
with Image.open(BytesIO(subprocess.check_output(["inkscape", "--pipe", "--export-type=png", "--export-filename=-"], input=svg))) as image:
    for point, expected in [((38,45), (255,215,0,255)),
                            ((52,45),(0,0,128,255)),
                            ((44,25),(0,0,128,255)),
                            ((28,75),(0,0,0,0))]:
        value = image.convert("RGBA").getpixel(point)
        print(point, value)
        assert (value[3] == 0 if expected[3] == 0 else value == expected)
stamp = ET.fromstring(svg).find(".//*[@data-line]")
assert stamp.get("data-line") == "5"
print("Source line recovered:", stamp.get("data-line"))
