"""Optional regeneration of the original raster, real OCR and published image."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
paper = Image.new("RGB", (1000,520), "#faf9f2")
ink = ImageDraw.Draw(paper)
font = ImageFont.truetype("DejaVuSerif.ttf", 42)
for y, text in [(28,"Harbor News"),(130,"The ferry dock opened at dawn."),
                (230,"Lanterns shine across the quay."),(390,"Price two cents.")]:
    ink.text((40,y),text,font=font,fill="#151515")
paper.save(folder/"source.png")
subprocess.run(["tesseract","source.png","scan","--psm","6","-l","eng","alto"],cwd=folder,check=True)
shown = paper.crop((55,95,875,345)).resize((410,125),Image.Resampling.LANCZOS)
shown.transpose(Image.Transpose.FLIP_LEFT_RIGHT).transpose(Image.Transpose.ROTATE_270).save(folder/"display.png")
