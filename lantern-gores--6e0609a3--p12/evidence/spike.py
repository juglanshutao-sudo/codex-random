"""V0: fit of a sinusoidal gore and a calibrated sheet crossing a tile seam."""
import math
from io import BytesIO
import fitz
from reportlab.pdfgen import canvas

mm = 72 / 25.4
radius = 150
count = 8
length = math.pi * radius
n = 2000
points = [(math.pi * radius / count * math.sin(math.pi*i/n), i*length/n) for i in range(n+1)]
seam = sum(math.dist(a,b) for a,b in zip(points, points[1:]))
print(f"D=300, N=8: centre {length:.4f} mm, flat seam {seam:.4f} mm, excess {100*(seam/length-1):.3f}%")
assert seam > 1.03*length
out = BytesIO()
c = canvas.Canvas(out, pagesize=(210*mm, 297*mm), invariant=1)
for world_offset in (0,232):
    # Same world point, -y sheet convention in PDF units.
    y = 297-30-(238-world_offset)
    c.line(35*mm,y*mm,85*mm,y*mm)
    c.showPage()
c.save()
with fitz.open(stream=out.getvalue(), filetype="pdf") as doc:
    for i,p in enumerate(doc):
        _,a,b = p.get_drawings()[0]["items"][0]
        span = abs(b.x-a.x)/mm
        recovered = a.y/mm - 30 + (0,232)[i]
        print(f"sheet {i+1}: PDF span {span:.4f} mm, recovered master y {recovered:.4f} mm")
        assert abs(span-50)<0.001 and abs(recovered-238)<0.001
print("Digital PDF and planar curve only. No print or assembly performed.")
