"""Build a withheld three-line crop experiment with three actual OCR reads per line."""
import argparse
import csv
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--font',default='/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf')
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True,parents=True)
    font = ImageFont.truetype(args.font,27)
    with (args.directory/'lines.tsv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(['document','line','split','truth','gray','binary','unsharp'])
        for line, truth, clipped in [('01','Transfer slip 26.',True),('02','',False),('03','Count 48 jars.',False)]:
            original = Image.new('L',(250,52),246)
            ImageDraw.Draw(original).text((12,2),truth,fill=28,font=font)
            # For 01 retain only the strip below the text. 02 is a legitimate blank.
            crop = original.crop((0,40,250,52)) if clipped else original
            original.save(args.directory/f'{line}-original.png')
            readings = []
            for suffix, image in [('gray',crop),('binary',crop.point(lambda p:255 if p>=150 else 0)),
                                 ('unsharp',ImageOps.autocontrast(crop).filter(ImageFilter.UnsharpMask(2,160,3)))]:
                path = args.directory/f'{line}-{suffix}.png'
                image.save(path)
                run = subprocess.run(['tesseract',str(path),'stdout','-l','eng','--psm','6'],
                                     check=True,capture_output=True,text=True)
                readings.append(run.stdout.strip())
            writer.writerow(['crop-check',line,'test',truth,*readings])
