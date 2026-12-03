"""One block, four opaque inks, and three irreversible reductions."""
import json
from pathlib import Path
import re

import fitz
from PIL import Image, ImageChops, ImageDraw

from .drawing import drawing


REGISTER = ((12, 13), (947, 13), (12, 585), (947, 585))
GRAY = (255, 191, 128, 64, 0)


def palette(path):
    config = json.loads(Path(path).read_text())
    inks = config["inks"]
    if len(inks) != 4 or any(not ink.get("name") for ink in inks):
        raise ValueError("specify four named inks")
    colors = [config["paper"], *(ink["color"] for ink in inks)]
    if not all(isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
        raise ValueError("colors must be #RRGGBB")
    rgb = [tuple(bytes.fromhex(c[1:])) for c in colors]
    if len(set(rgb)) != 5:
        raise ValueError("paper and four inks must be distinct")
    return rgb


def planning_map(scale):
    if scale not in (1, 2, 3, 4):
        raise ValueError("scale must be 1, 2, 3, or 4")
    fitz.TOOLS.set_aa_level(0)
    with fitz.open(stream=drawing().encode(), filetype='svg') as svg:
        pix = svg[0].get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csGRAY)
    gray = Image.frombytes('L', (pix.width, pix.height), pix.samples)
    rank = gray.point([min(range(5), key=lambda j:abs(value-GRAY[j])) for value in range(256)])
    # Four permanently raised crosshairs in the paper margin are part of the block.
    pen = ImageDraw.Draw(rank)
    for x, y in REGISTER:
        x *= scale
        y *= scale
        pen.line((x-3*scale, y, x+3*scale, y), fill=4, width=scale)
        pen.line((x, y-3*scale, x, y+3*scale), fill=4, width=scale)
    return rank


def count(mask):
    return mask.histogram()[255]


def remove(block, cut):
    if block.mode != '1' or cut.mode != '1' or cut.size != block.size:
        raise ValueError("a cut must be a same-size binary mask")
    if not cut.getbbox():
        raise ValueError("each cut must remove relief")
    if ImageChops.logical_and(cut, ImageChops.invert(block)).getbbox():
        raise ValueError("cut extends outside remaining relief")
    result = ImageChops.logical_xor(block, cut)
    if not result.getbbox():
        raise ValueError("empty remaining relief")
    return result


def ink_sheet(size, mask, paper, ink):
    proof = Image.new('RGB', size, paper)
    proof.paste(ink, mask=mask)
    return proof


def equal(a, b, message):
    if a.size != b.size or a.mode != b.mode or ImageChops.difference(a, b).getbbox():
        raise ValueError(message)


def open_png(path, mode):
    with Image.open(path) as stored:
        if stored.format != 'PNG' or stored.mode != mode:
            raise ValueError(f"incorrect PNG mode in {path.name}")
        stored.load()
        return stored.copy()


def press(out, scale, inkfile):
    colors = palette(inkfile)
    rank = planning_map(scale)
    out.mkdir(parents=True, exist_ok=True)
    for folder in ('blocks', 'proofs', 'impressions', 'cuts'):
        (out/folder).mkdir(exist_ok=True)
    block = Image.new('1', rank.size, 255)
    sheet = Image.new('RGB', rank.size, colors[0])
    for i, color in enumerate(colors[1:], 1):
        cut = rank.point([255 if v == i-1 else 0 for v in range(256)], mode='1')
        block = remove(block, cut)
        if i > 1:
            cut.save(out/'cuts'/f'{i-1}-to-{i}.png')
        block.save(out/'blocks'/f'{i}.png')
        ink_sheet(rank.size, block, colors[0], color).save(out/'proofs'/f'{i}.png', dpi=(300,300))
        sheet.paste(color, mask=block)
        sheet.save(out/'impressions'/f'{i}.png', dpi=(300,300))
    make_pdf(out)
    return verify(out, inkfile)


def make_pdf(out):
    """A4 landscape, 243.84-mm image width: exactly 300 ppi at scale 3."""
    mm = 72/25.4
    with fitz.open() as pdf:
        p=pdf.new_page(width=297*mm, height=210*mm)
        w, h = 243.84*mm, 152.4*mm
        x, y = (p.rect.width-w)/2, (p.rect.height-h)/2
        p.insert_image(fitz.Rect(x,y,x+w,y+h), filename=str(out/'impressions'/'4.png'))
        pdf.set_metadata({'title':'巷口最后一张年画', 'subject':'四色减版套印 · 黄朱赭靛'})
        pdf.save(out/'last-market.pdf', garbage=3, deflate=True, no_new_id=True)


def check_visible_page(page, rect, final_png, dpi):
    """Compare the flattened A4 sheet, including annotations, against a clean print."""
    matrix = fitz.Matrix(dpi/72, dpi/72)
    def flatten(p):
        pix = p.get_pixmap(matrix=matrix, colorspace=fitz.csRGB, alpha=False, annots=True)
        return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)

    with fitz.open() as expected:
        blank = expected.new_page(width=page.rect.width, height=page.rect.height)
        blank.insert_image(rect, filename=str(final_png))
        reference = flatten(blank)
    actual = flatten(page)
    # Normalize the same rasterizer's sub-unit rounding at the image boundary.
    difference = ImageChops.difference(actual, reference)
    if difference.point([0 if v <= 2 else 255 for v in range(256)]*3).getbbox():
        raise ValueError("visible PDF page differs from final print")


def verify(out, inkfile):
    colors = palette(inkfile)
    first = open_png(out/'blocks'/'1.png','1')
    scale, rem = divmod(first.width,960)
    if rem or scale not in (1,2,3,4) or first.height != scale*600:
        raise ValueError("unsupported sheet size")
    previous = Image.new('1', first.size, 255)
    sheet = Image.new('RGB', first.size, colors[0])
    final_samples = []
    rows = []
    for i, color in enumerate(colors[1:], 1):
        block = open_png(out/'blocks'/f'{i}.png','1')
        if block.size != first.size:
            raise ValueError("inconsistent block size")
        additions = ImageChops.logical_and(block, ImageChops.invert(previous))
        if additions.getbbox():
            raise ValueError(f"block {i} restores previously cut relief")
        cut = ImageChops.logical_xor(previous, block)
        equal(remove(previous, cut), block, f"invalid reduction {i}")
        if i > 1:
            equal(open_png(out/'cuts'/f'{i-1}-to-{i}.png','1'), cut, f"cut differs at {i}")
        for x,y in REGISTER:
            if not block.getpixel((x*scale,y*scale)):
                raise ValueError(f"registration mark missing at {i}")
        proof = open_png(out/'proofs'/f'{i}.png','RGB')
        actual = open_png(out/'impressions'/f'{i}.png','RGB')
        equal(ink_sheet(first.size, block, colors[0], color), proof, f"wrong single proof {i}")
        sheet.paste(color, mask=block)
        equal(sheet, actual, f"wrong accumulated ink at stage {i}")
        row = {'stage':i,'remaining_pixels':count(block),'newly_removed_pixels':count(cut),
               'restored_pixels':count(additions),'registration_points':4}
        if i > 1:
            # Sample near the block's center instead of automatically choosing the margin.
            from_y = block.height//2
            region = cut.crop((0,from_y,block.width,block.height))
            box = region.getbbox()
            y = from_y+box[1] if box else cut.getbbox()[1]
            x = cut.crop((0,y,block.width,y+1)).getbbox()[0]
            row['sample_xy']=[x,y]
            row['preserved_rgb']=list(actual.getpixel((x,y)))
            if row['preserved_rgb'] != list(colors[i-1]):
                raise ValueError("sample lost previous color")
            final_samples.append((x,y,colors[i-1]))
        rows.append(row)
        previous = block
    for x,y,rgb in final_samples:
        if sheet.getpixel((x,y)) != rgb:
            raise ValueError("sample changed after a later pull")
    with fitz.open(out/'last-market.pdf') as pdf:
        if len(pdf)!=1 or abs(pdf[0].rect.width-297*72/25.4)>.1:
            raise ValueError("wrong A4 landscape print sheet")
        if abs(pdf[0].rect.height-210*72/25.4)>.1:
            raise ValueError("wrong A4 landscape height")
        imgs=pdf[0].get_images(full=True)
        if len(imgs)!=1 or tuple(imgs[0][2:4])!=first.size:
            raise ValueError("wrong embedded print resolution")
        pix=fitz.Pixmap(pdf,imgs[0][0])
        equal(Image.frombytes('RGB',(pix.width,pix.height),pix.samples), sheet, "PDF differs from last pull")
        rect=pdf[0].get_image_rects(imgs[0][0])[0]
        if abs(rect.width-243.84*72/25.4)>.1 or abs(rect.height-152.4*72/25.4)>.1:
            raise ValueError("wrong physical image dimensions")
        page_center = pdf[0].rect.tl + (pdf[0].rect.br - pdf[0].rect.tl)*0.5
        if abs((rect.x0+rect.x1)/2 - page_center.x)>.1 or abs((rect.y0+rect.y1)/2 - page_center.y)>.1:
            raise ValueError("print is not centered on its A4 sheet")
        check_visible_page(pdf[0], rect, out/'impressions'/'4.png', 100*scale)
    return {'visible_pdf_dpi':100*scale,'size':list(first.size),'proof_count':4,'cumulative_count':4,'cut_comparisons':3,
            'register_xy':[[x*scale,y*scale] for x,y in REGISTER],
            'print_ppi':round(first.width/(243.84/25.4),2),'states':rows}
