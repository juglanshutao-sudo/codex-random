"""Reproduce the blind-mask evaluation. Paths are relative to this script."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import patchkiln as pk


def mask_for(shape, kind, seed):
    rng = np.random.default_rng(seed)
    if kind.startswith('points'):
        return rng.random(shape) < int(kind.split('-')[1]) / 100
    mask = np.zeros(shape, bool)
    height, width = shape
    if kind == 'blocks':
        for _ in range(4):
            y = rng.integers(0, height - 14)
            x = rng.integers(0, width - 14)
            mask[y:y + 14, x:x + 14] = True
    elif kind == 'scratches':
        for x in rng.choice(width - 12, size=5, replace=False):
            for y in range(height):
                x0 = x + int(6 + 5 * np.sin(y / 31 + x))
                mask[y, x0:x0 + 2] = True
    else:
        raise ValueError('unknown mask')
    return mask


def score(truth, image, missing):
    # Compare the actual quantized pixels that are available in the PNG.
    error = truth[missing] - np.rint(image[missing] * 255) / 255
    mse = float(np.mean(error ** 2))
    return dict(psnr_db=round(-10 * math.log10(mse), 4) if mse else None,
                mae_graylevels=round(float(np.mean(abs(error))) * 255, 4))


def contact_sheet(rows, dest):
    width, height = rows[0][1][0].size
    headers = ['Original', 'Masked input', 'Nearest', 'Harmonic', 'PatchKiln']
    sheet = Image.new('RGB', (len(headers) * (width + 8) + 84, len(rows) * (height + 9) + 35), '#f5f3ed')
    draw = ImageDraw.Draw(sheet)
    for i, header in enumerate(headers):
        draw.text((82 + i * (width + 8), 11), header, fill='#23241f')
    for j, (label, images) in enumerate(rows):
        y = 31 + j * (height + 9)
        draw.text((5, y + height // 2), label, fill='#23241f')
        for i, image in enumerate(images):
            sheet.paste(image, (82 + i * (width + 8), y))
    sheet.save(dest)


def main():
    root = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=root / 'evidence')
    args = p.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    example = root / 'examples'
    truth = pk.read_image(example / 'portrait.png')
    atoms, meta = pk.load_model(example / 'model.npz')
    if meta['train_sha256'] == pk.file_hash(example / 'portrait.png'):
        raise ValueError('test image matches training image')
    results = []
    sheet_rows = []
    for kind in ('points-25', 'points-55', 'scratches', 'blocks'):
        for seed in (13, 37, 61):
            mask = mask_for(truth.shape, kind, seed)
            damaged = np.where(mask, 0., truth)
            nearest, harmonic = pk.spatial_fill(damaged, mask)
            restored, stats = pk.restore(damaged, mask, atoms)
            if not np.array_equal(restored[~mask], truth[~mask]):
                raise AssertionError('known pixels changed')
            results.append(dict(mask=kind, seed=seed, **stats,
                                nearest=score(truth, nearest, mask),
                                harmonic=score(truth, harmonic, mask),
                                learned=score(truth, restored, mask)))
            if seed == 13:
                images = [Image.fromarray(np.rint(im * 255).astype('uint8'))
                          for im in (truth, damaged, nearest, harmonic, restored)]
                sheet_rows.append((kind, images))
                if kind == 'points-55':
                    for img, name in [(images[1], 'damaged.png'), (images[4], 'restored.png'),
                                      (Image.fromarray(mask.astype('uint8') * 255), 'mask.png')]:
                        img.save(out / name)
    record = dict(model_sha256=pk.file_hash(example / 'model.npz'), training=meta,
                  test_sha256=pk.file_hash(example / 'portrait.png'),
                  metric='missing pixels only; 8-bit PNG values', trials=results)
    (out / 'benchmark.json').write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    contact_sheet(sheet_rows, out / 'comparison.png')
    for kind in ('points-25', 'points-55', 'scratches', 'blocks'):
        group = [r for r in results if r['mask'] == kind]
        print(kind, *(f"{key}={np.mean([r[key]['psnr_db'] for r in group]):.2f}dB"
                      for key in ('nearest', 'harmonic', 'learned')))


if __name__ == '__main__':
    main()
