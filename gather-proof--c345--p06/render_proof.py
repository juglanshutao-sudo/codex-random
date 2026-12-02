"""Render the first physical sheet, front above back, from an imposed PDF."""
from pathlib import Path
import sys
import pymupdf as pdf
from PIL import Image, ImageDraw, ImageFont


def render(input_path, output_path):
    with pdf.open(input_path) as document:
        faces = []
        for page in list(document)[:2]:
            image = page.get_pixmap(matrix=pdf.Matrix(1, 1), alpha=False)
            faces.append(Image.frombytes('RGB', (image.width, image.height), image.samples))
    width, height = faces[0].size
    canvas = Image.new('RGB',(width+48,(height+70)*2+18), '#e0e3de')
    draw = ImageDraw.Draw(canvas)
    for index, face in enumerate(faces):
        top = index * (height+70) + 20
        draw.text((24,top), ['SHEET 01   /   FRONT','SHEET 01   /   BACK'][index],
                  font=ImageFont.load_default(size=16),fill='#244445')
        canvas.paste(face,(24,top+29))
    canvas.save(output_path)


if __name__ == '__main__':
    render(Path(sys.argv[1]), Path(sys.argv[2]))
