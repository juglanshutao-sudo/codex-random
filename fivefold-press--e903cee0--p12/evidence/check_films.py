"""Rasterize generated film positives and compare their painted sum to the plate."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


def raster(directory, source):
    dest = directory/(source.stem+'.png')
    subprocess.run(['inkscape',str(source),'--export-height=1188',f'--export-filename={dest}'],check=True)
    with Image.open(dest) as image:
        return np.asarray(image.convert('RGB'),dtype=float)


def rgb(hex_color):
    return np.array(list(bytes.fromhex(hex_color[1:])),dtype=float)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path,help='complete directory created using press.py --films')
    bundle=parser.parse_args().bundle
    manifest=json.loads((bundle/'films'/'inks.json').read_text())
    recipe=json.loads((bundle/'recipe.json').read_text())
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        art=raster(directory,bundle/'plate.svg')
        stock=rgb(manifest['stock_rgb'])
        composite=np.zeros_like(art)+stock
        for film in manifest['films']:
            image=raster(directory,bundle/'films'/film['file'])
            coverage=1-image[:,:,0]/255.
            composite+=coverage[:,:,None]*(rgb(film['target_rgb'])-stock)
    x,y,w,h=recipe['window_xywh_mm']
    scale=art.shape[0]/recipe['page_mm'][1]
    crop=np.abs(art-composite)[round(y*scale):round((y+h)*scale),round(x*scale):round((x+w)*scale)]
    good=100*(crop.max(axis=2)<=2).mean()
    print(f'{len(manifest["films"])} inks; {crop.shape[1]} × {crop.shape[0]} pixel art window')
    print(f'Mean absolute channel difference {crop.mean():.6f}/255')
    print(f'Pixels within two levels per channel {good:.4f}%')
    return int(good<99 or crop.mean()>.5)


if __name__=='__main__':
    raise SystemExit(main())
