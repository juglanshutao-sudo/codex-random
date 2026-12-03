"""Check the entire mirror window and four painted corners through UI and printed PDF."""
import argparse
import functools
import io
import json
import subprocess
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BG = (251,241,214)
MARKS = [('pine', '#194e49', [(0,0),(28,0),(0,25)]),
         ('vermilion', '#d45635', [(100,0),(73,0),(100,18)]),
         ('gold', '#e5aa31', [(100,100),(100,67),(79,100)]),
         ('umber', '#382f32', [(0,100),(31,100),(0,88)])]

def assess(im, expected_blank):
    im = im.convert('RGB')
    bg = Image.new('RGB', im.size, BG)
    if expected_blank:
        extremes = ImageChops.difference(bg, im).getextrema()
        peak = max(hi for _,hi in extremes)
        if peak > 2:
            print('Blank difference bounds',ImageChops.difference(bg,im).getbbox(), im.getpixel((0,0)), im.getpixel((120,120)), im.getpixel((239,239)), flush=True)
        assert peak <= 2, f'blank window contains printed marks: peak colour difference {peak}'
        return peak
    pen = ImageDraw.Draw(bg)
    for _, colour, pts in MARKS:
        pen.polygon([(x*im.width/100,y*im.height/100) for x,y in pts], fill=colour)
    # Sample well inside each corner, including colours and handedness; compare total area.
    for x,y in [(3,3),(im.width-4,3),(im.width-4,im.height-4),(3,im.height-4)]:
        assert max(abs(u-v) for u,v in zip(bg.getpixel((x,y)), im.getpixel((x,y))))<=12
    error = sum(ImageStat.Stat(ImageChops.difference(bg,im)).mean)/3
    assert error < 3.6, error
    return error

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def run(counts, save):
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            b=pw.chromium.launch(executable_path='/usr/bin/chromium',
                                 args=['--no-sandbox','--disable-dev-shm-usage'])
            page=b.new_page(viewport={'width':1280,'height':900})
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.evaluate('document.fonts.ready')
            folder=Path(tmp)
            for n in counts:
                shapes=[dict(ink=ink,points=pts) for ink,_,pts in MARKS]
                # Alternate blank and ink for all n; the odd n seam closes onto frame zero.
                frames=[[] if i%2==0 else shapes for i in range(n)]
                score=folder/'edge.json'
                score.write_text(json.dumps(dict(format='paper-eclipse/1', title=f'Edge {n}',fps=8,frames=frames)))
                page.locator('#file').set_input_files(str(score))
                page.wait_for_function("s => document.querySelector('#title').value===s",arg=f'Edge {n}')
                page.locator('#mirrorTab').click()
                if save and n==6:
                    page.screenshot(path=str(save/'v2-blank.png'))
                # Give the real mirror SVG an integral 240-pixel square viewport for comparison.
                style=page.add_style_tag(content='#plateView svg{position:fixed;left:16px;top:80px;width:240px;height:240px;z-index:2;pointer-events:none}')
                peak, errors=0,[]
                browser_frames = 0
                for i in range(n):
                    page.locator('#frames button').nth(i).click()
                    png=page.locator('#plateView svg').screenshot()
                    val=assess(Image.open(io.BytesIO(png)), not frames[i])
                    if frames[i]: errors.append(val)
                    else: peak=max(peak,val)
                    browser_frames += 1
                style.evaluate('node => node.remove()')
                if save and n==6:
                    page.locator('#frames button').nth(1).click()
                    page.screenshot(path=str(save/'v2-edges.png'))
                subprocess.run(['node',str(ROOT/'export.js'),str(score),str(folder)],check=True,stdout=subprocess.DEVNULL)
                subprocess.run(['python',str(ROOT/'render_edition.py'),str(folder)],check=True,capture_output=True)
                with Image.open(folder/'mirror.gif') as gif:
                    assert gif.n_frames==n, (gif.n_frames,n)
                    for i in range(n):
                        gif.seek(i)
                        val=assess(gif,not frames[i])
                        if frames[i]: errors.append(val)
                        else: peak=max(peak,val)
                print(f'{n:2d} cells | UI {browser_frames:2d} frames | PDF/GIF {n:2d} frames | blank max {peak}/255 | edge max MAE {max(errors):.3f}/255', flush=True)
            b.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--count',type=int,choices=range(6,17))
    p.add_argument('--screenshots',type=Path)
    args=p.parse_args()
    run([args.count] if args.count else range(6,17),args.screenshots)
