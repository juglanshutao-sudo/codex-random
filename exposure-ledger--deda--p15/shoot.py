"""逐格曝光单 · an offline raster exposure-sheet camera."""
import argparse
import csv
import hashlib
import io
import json
import shutil
import struct
import sys
import tempfile
import zlib
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageChops
from proof import write_proof


@dataclass
class Shot:
    size: tuple
    fps: int
    layers: list
    cels: dict
    rows: list
    actions: list
    title: str


def records(reader):
    index = 0
    while True:
        start_line = reader.line_num + 1
        try:
            row = next(reader)
        except StopIteration:
            return
        except csv.Error as exc:
            label = '表头' if index == 0 else f'第 {index} 格'
            raise ValueError(f'sheet.csv {label}（起始行 {start_line}）：{exc}') from exc
        yield row
        index += 1


def load(folder):
    config = json.loads((folder / 'shot.json').read_text(encoding='utf-8'))
    if not isinstance(config, dict) or config.get('version') != 1:
        raise ValueError('shot.json 需要 version 1')
    size = config.get('size')
    fps = config.get('fps')
    if not isinstance(size, list) or len(size) != 2 or any(type(x) is not int or not 1 <= x <= 4096 for x in size):
        raise ValueError('size 需要两个 1–4096 的整数')
    if type(fps) is not int or not 1 <= fps <= 120:
        raise ValueError('fps 必须为 1–120 的整数')
    layers = config.get('layers')
    if (not isinstance(layers, list) or not layers or
        any(not isinstance(x, str) or not x.strip() or x != x.strip() or x in ('frame', 'note', 'start_s', 'end_s', 'rgba_sha256') for x in layers)
        or len(layers) != len(set(layers))):
        raise ValueError('layers 需要互异的有效列名（底层在前）')
    title = config.get('title', folder.resolve().name)
    if not isinstance(title, str) or not title.strip():
        raise ValueError('title 需要非空文本')
    rows, cels, actions = [], {}, []
    state = [None] * len(layers)
    with (folder / 'sheet.csv').open(encoding='utf-8-sig', newline='') as src:
        reader = records(csv.reader(src, strict=True))
        if next(reader, []) != ['frame', *layers, 'note']:
            raise ValueError('sheet.csv 表头应为 ' + ','.join(['frame', *layers, 'note']))
        for frame, row in enumerate(reader, 1):
            if len(row) != len(layers) + 2 or row[0] != str(frame):
                raise ValueError(f'第 {frame} 格：需要连续帧号与完整列数')
            for idx, raw in enumerate(row[1:-1]):
                cell = raw.strip()
                context = f'第 {frame} 格 {layers[idx]} 层'
                if cell == '.':
                    if frame == 1:
                        raise ValueError(f'{context}：第一格需填画号或 -')
                    continue
                if cell == '-':
                    state[idx] = None
                    continue
                if not cell or any(c in cell for c in '/\\\x00') or cell in ('..',):
                    raise ValueError(f'{context}：无效画号 {cell!r}')
                if cell not in cels:
                    path = folder / 'cels' / (cell + '.png')
                    try:
                        with Image.open(path) as im:
                            if im.format != 'PNG' or im.size != tuple(size) or im.n_frames != 1:
                                raise ValueError('需要同尺寸的静态 PNG')
                            cels[cell] = im.convert('RGBA')
                    except (OSError, ValueError) as exc:
                        raise ValueError(f'{context}：{path.name}，{exc}') from exc
                state[idx] = cell
            rows.append((tuple(state), row[-1]))
            actions.append(tuple(raw.strip() for raw in row[1:-1]))
    if not rows:
        raise ValueError('sheet.csv 至少需要一格')
    return Shot(tuple(size), fps, layers, cels, rows, actions, title)


def composite(shot, state):
    frame = Image.new('RGBA', shot.size)
    for cell in state:
        if cell is not None:
            frame.alpha_composite(shot.cels[cell])
    return frame


def chunk(out, kind, body):
    out.write(struct.pack('>I', len(body)) + kind + body +
              struct.pack('>I', zlib.crc32(kind + body)))


def png_data(frame):
    buf = io.BytesIO()
    frame.save(buf, 'PNG')
    data = buf.getvalue()
    start = 8
    while start < len(data):
        length, tag = struct.unpack_from('>I4s', data, start)
        if tag == b'IDAT':
            yield data[start + 8:start + 8 + length]
        start += 12 + length


def render(shot, dest):
    (dest / 'frames').mkdir()
    with (dest / 'preview.png').open('wb') as out, (dest / 'ledger.csv').open('w', encoding='utf-8', newline='') as log:
        out.write(b'\x89PNG\r\n\x1a\n')
        chunk(out, b'IHDR', struct.pack('>IIBBBBB', *shot.size, 8, 6, 0, 0, 0))
        chunk(out, b'acTL', struct.pack('>II', len(shot.rows), 0))
        seq, prev = 0, None
        writer = csv.writer(log)
        writer.writerow(['frame', 'start_s', 'end_s', *shot.layers, 'note', 'rgba_sha256'])
        for idx, (state, note) in enumerate(shot.rows):
            frame = composite(shot, state)
            frame.save(dest / 'frames' / f'{idx + 1:05}.png')
            writer.writerow([idx + 1, Fraction(idx, shot.fps), Fraction(idx + 1, shot.fps),
                             *(cell or '-' for cell in state), note, hashlib.sha256(frame.tobytes()).hexdigest()])
            box = (0, 0, *shot.size)
            if prev is not None:
                box = ImageChops.difference(frame, prev).getbbox(alpha_only=False) or (0, 0, 1, 1)
            region = frame.crop(box)
            chunk(out, b'fcTL', struct.pack('>IIIIIHHBB', seq, *region.size, *box[:2], 1, shot.fps, 0, 0))
            seq += 1
            for data in png_data(region):
                if idx == 0:
                    chunk(out, b'IDAT', data)
                else:
                    chunk(out, b'fdAT', struct.pack('>I', seq) + data)
                    seq += 1
            prev = frame
        chunk(out, b'IEND', b'')
    write_proof(shot, dest)


def publish(shot, dest):
    if dest.exists():
        raise ValueError(f'输出 {dest} 已存在，请指定新的输出目录')
    dest.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.shoot-', dir=dest.parent))
    try:
        render(shot, stage)
        stage.rename(dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_text in [('check', '核查输入、画号与时长'), ('render', '拍摄 PNG 序列、动态 PNG 与账目')]:
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument('shot', type=Path, help='含 shot.json 与 sheet.csv 的目录')
        if name == 'render':
            sub.add_argument('output', type=Path, help='新的输出目录')
    args = parser.parse_args()
    try:
        shot = load(args.shot)
        if args.command == 'render':
            publish(shot, args.output)
        print(f'{len(shot.rows)} 格 · {shot.fps} fps · {Fraction(len(shot.rows), shot.fps)} 秒 · {len(shot.layers)} 层 · {len(shot.cels)} 张画稿')
    except (OSError, ValueError, csv.Error) as exc:
        sys.exit(f'摄影单错误：{exc}')


if __name__ == '__main__':
    main()
