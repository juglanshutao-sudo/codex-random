"""Build a portable set of indexed frames, chronological contact sheets and cue manifest."""
from hashlib import sha256
import io
import json
from zipfile import ZipFile, ZipInfo

from PIL import Image, ImageDraw, ImageFont

COLS, ROWS = 3, 3
CELL_W, CELL_H, PAD = 312, 240, 12


class ContactArchive:
    def __init__(self, sink):
        try:
            self.font = ImageFont.load_default(size=16)
        except TypeError as exc:
            raise ValueError('batch requires Pillow >= 10.1') from exc
        self.zip = ZipFile(sink, 'w')
        self.page = []
        self.pages = 0
        self.frames = []

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.zip.close()

    def write(self, path, data):
        # A fixed ZIP timestamp makes the same track and request list reproducible.
        self.zip.writestr(ZipInfo(path), data)

    def add(self, number, data, warnings):
        path = f'frames/{number:09d}.png'
        self.write(path, data)
        with Image.open(io.BytesIO(data)) as image:
            thumb = image.convert('RGBA')
        thumb.thumbnail((288,192), Image.Resampling.NEAREST)
        self.page.append((number,thumb))
        self.frames.append(dict(packet=number, seconds=f'{number/300:.6f}', path=path,
                                sheet=f'sheets/{self.pages+1:03d}.png',
                                cell=len(self.page), warnings_before_or_at=warnings,
                                png_sha256=sha256(data).hexdigest()))
        if len(self.page) == COLS*ROWS:
            self.flush_page()

    def flush_page(self):
        if not self.page:
            return
        self.pages += 1
        columns = min(COLS, len(self.page))
        rows = (len(self.page)+COLS-1)//COLS
        canvas = Image.new('RGB',(columns*CELL_W,rows*CELL_H),'#eff0eb')
        draw = ImageDraw.Draw(canvas)
        for i,(number,thumb) in enumerate(self.page):
            x,y = (i%COLS)*CELL_W+PAD,(i//COLS)*CELL_H+PAD
            left,top=x+(288-thumb.width)//2,y+(192-thumb.height)//2
            matte = Image.new('RGBA',thumb.size,'#ced2d5')
            squares = ImageDraw.Draw(matte)
            for sy in range(0,thumb.height,8):
                for sx in range((sy//8%2)*8,thumb.width,16):
                    squares.rectangle((sx,sy,sx+7,sy+7),fill='#eef0ef')
            matte.alpha_composite(thumb)
            canvas.paste(matte.convert('RGB'),(left,top))
            minutes,second=divmod(number/300,60)
            draw.text((x,y+199),f'{int(minutes):02d}:{second:06.3f}',font=self.font,fill='#142432')
            draw.text((x+288,y+199),f'#{number}',font=self.font,fill='#475663',anchor='ra')
        buffer=io.BytesIO()
        canvas.save(buffer,format='PNG')
        self.write(f'sheets/{self.pages:03d}.png',buffer.getvalue())
        self.page.clear()

    def finish(self, manifest):
        self.flush_page()
        manifest['frames'] = self.frames
        manifest['sheets'] = self.pages
        self.write('manifest.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
