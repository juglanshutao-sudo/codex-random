"""双目刻片 · Stereofold. Python 3.10+."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import sys
import tempfile

from PIL import Image

from artwork import sample
from formats import LIMIT, parse_depth, read_depth
from geometry import Geometry, process
from printing import proof, sheet_size
from recover import recover
from plate_quality import visible_plate

PALETTES = {
    'lagoon': ('102f3b','1d5965','39928b','90c1aa','efd8aa','e88b68'),
    'lichen': ('232b26','526341','96a465','ded5a3','f2ecce','a86e4f'),
    'ink': ('151915','fffdf6')
}


def save_json(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def make_bundle(dest, depth, raw, geom, seed, palette, title):
    if not title.strip() or len(title)>72 or any(ord(c)<32 for c in title):
        raise ValueError("作品名须为 1 至 72 个可打印字符")
    if abs(seed) >= 2**63:
        raise ValueError("种子须为有符号 63 位范围内的整数")
    if dest.exists():
        raise ValueError(f"输出目录已存在，请指定新目录：{dest}")
    aw, ah = (n*25.4/geom.dpi for n in (depth.width,depth.height))
    pw, ph, paper = sheet_size(aw, ah)
    physical = dict(art_mm=[aw,ah], page_mm=[pw,ph], page=paper,dpi=geom.dpi,
                    guide_separation_mm=geom.separation(0)*25.4/geom.dpi,
                    far_shift_px=geom.separation(0), near_shift_px=geom.separation(1),
                    calibration_ruler_mm=25)
    dest.parent.mkdir(parents=True,exist_ok=True)
    colors = PALETTES[palette]
    data, diagnostics = process(depth,geom,rng=random.Random(seed),colors=len(colors))
    if not diagnostics['passed']:
        raise ValueError("可见像素不足或纹理对照退化，请调整景深、画幅或种子")
    art = Image.frombytes('P',(depth.width,depth.height),bytes(data))
    art.putpalette(bytes.fromhex(''.join(colors)))
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.stereofold-') as tmp:
        work = Path(tmp)/'bundle'
        work.mkdir()
        art.save(work/'art.png',dpi=(geom.dpi,geom.dpi),optimize=True,bits=4 if len(colors)>2 else 1)
        (work/'depth.pgm').write_bytes(raw)
        proof(work/'sheet.pdf',art,physical,title,seed,palette)
        report = dict(format_version=1,title=title,seed=seed,palette=palette,
                      depth_sha256=hashlib.sha256(raw).hexdigest(),dimensions_px=[depth.width,depth.height],
                      geometry=asdict(geom), print=physical,diagnostics=diagnostics)
        save_json(work/'report.json',report)
        work.rename(dest)
    print(f"{dest}/sheet.pdf  ·  {paper}  ·  图幅 {aw:.2f} × {ah:.2f} mm")
    return 0


def verify(dest, alternative):
    report = json.loads((dest/'report.json').read_text(encoding='utf-8'))
    if report['format_version'] != 1:
        raise ValueError('未知报告版本')
    depth, raw = read_depth(dest/'depth.pgm')
    if hashlib.sha256(raw).hexdigest() != report['depth_sha256']:
        raise ValueError("源深度图与报告的 SHA-256 不一致")
    g = Geometry(**report['geometry'])
    with Image.open(alternative or dest/'art.png') as art:
        if art.size != (depth.width,depth.height):
            print("图像尺寸与源深度不一致",file=sys.stderr)
            return 1
        visible, issue = visible_plate(art)
        if issue:
            print(json.dumps(dict(status=issue, passed=False)))
            return 1
        pixels = memoryview(visible.convert('RGBA').tobytes()).cast('I')
    _, metrics = process(depth,g,pixels=pixels)
    print(json.dumps(metrics,ensure_ascii=False,indent=2))
    return 0 if metrics['passed'] else 1


def reveal(source, dest, near, far):
    if dest.exists():
        raise ValueError("校样目录已存在，请指定新目录")
    with Image.open(source) as art:
        if art.width * art.height > LIMIT:
            raise ValueError("图片超过 600 万像素")
        shifts, confidence, visual, metrics = recover(art, near, far)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.stereofold-') as tmp:
        work = Path(tmp)/'proof'
        work.mkdir()
        shifts.save(work/'shifts.png')
        confidence.save(work/'confidence.png')
        visual.save(work/'recovered.png')
        save_json(work/'recovery.json',metrics)
        work.rename(dest)
    print(f"{dest}/recovered.png  ·  可估视差 {metrics['estimated_cells']}/{metrics['eligible_cells']} 个内部格点")
    return 0


def main(args=None):
    p = argparse.ArgumentParser(description='双目刻片 · 将 PGM 深度图制成带校准尺的随机点立体印样')
    sub = p.add_subparsers(required=True,dest='command')
    for command, description in [('render','制作印样'),('demo','制作原创海月浮雕样张')]:
        parser = sub.add_parser(command,help=description)
        if command=='render':
            parser.add_argument('source',type=Path,help='P2/P5 深度图，亮近暗远')
        parser.add_argument('output',type=Path,help='将创建的新目录')
        parser.add_argument('--title',default='Pelagic bell' if command=='demo' else 'Depth impression')
        parser.add_argument('--seed',type=int,default=318,help='随机种子，默认 318')
        parser.add_argument('--palette',choices=tuple(PALETTES),default='lagoon')
        for name, default, help_text in [
            ('dpi',120,'纸面每英寸像素数'),('eye-mm',63,'双眼间距 (mm)'),
            ('view-mm',400,'眼到纸面的距离 (mm)'),('near-mm',115,'最亮处的纸后距离 (mm)'),
            ('far-mm',250,'最暗处的纸后距离 (mm)')]:
            parser.add_argument('--'+name,type=float,default=default,help=f'{help_text}，默认 {default}')
    v = sub.add_parser('verify',help='直接解码点图，核对深度对应关系')
    v.add_argument('bundle',type=Path)
    v.add_argument('--art',type=Path,help='改用同尺寸无损点图进行对照')
    r = sub.add_parser('reveal',help='只从无损点图估计视差，透明区域表示证据不足')
    r.add_argument('art',type=Path)
    r.add_argument('output',type=Path,help='将创建的新校样目录')
    r.add_argument('--near-px',required=True,type=int,help='搜索起点，单位像素')
    r.add_argument('--far-px',required=True,type=int,help='搜索终点，单位像素')
    opts = p.parse_args(args)
    try:
        if opts.command=='reveal':
            return reveal(opts.art,opts.output,opts.near_px,opts.far_px)
        if opts.command=='verify':
            return verify(opts.bundle,opts.art)
        geom = Geometry(opts.dpi,opts.eye_mm,opts.view_mm,opts.near_mm,opts.far_mm)
        if opts.command=='demo':
            raw = sample()
            depth = parse_depth(raw)
        else:
            depth, raw = read_depth(opts.source)
        return make_bundle(opts.output,depth,raw,geom,opts.seed,opts.palette,opts.title)
    except (ValueError, OSError, KeyError, TypeError, OverflowError) as error:
        print(f'双目刻片：{error}',file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
