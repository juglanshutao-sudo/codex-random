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


def dct_atoms(side, count):
    """Fixed overcomplete 2D cosine bank, ordered by spatial frequency."""
    frequencies = math.ceil(math.sqrt(count + 1))
    pos = np.arange(side) + .5
    basis = np.cos(np.pi * np.arange(frequencies)[:, None] * pos / frequencies)
    pairs = sorted(((u, v) for u in range(frequencies) for v in range(frequencies)
                    if u or v), key=lambda uv: (sum(j*j for j in uv), uv))
    atoms = np.array([np.outer(basis[u], basis[v]).ravel() for u, v in pairs[:count]])
    atoms -= atoms.mean(axis=1, keepdims=True)
    return atoms / np.linalg.norm(atoms, axis=1, keepdims=True)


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


def zoom_sheet(truth, mask, methods, dest):
    # Fixed block/seed. Select the rightmost-lowest missing pixel by scan order,
    # then center a common 30x30 window around this part of the uniform.
    y, x = np.argwhere(mask)[-1]
    top = max(0, min(int(y) - 20, truth.shape[0] - 30))
    left = max(0, min(int(x) - 20, truth.shape[1] - 30))
    view = np.s_[top:top + 30, left:left + 30]
    crop_mask = mask[view]
    width = 160
    sheet = Image.new('RGB', (width * len(methods) + 12, 206), '#f5f3ed')
    draw = ImageDraw.Draw(sheet)
    for idx, (name, img) in enumerate(methods):
        x0 = 8 + idx * width
        crop = Image.fromarray(np.rint(img[view] * 255).astype('uint8')).convert('RGB')
        if name == 'Masked area':
            for cy, cx in np.argwhere(crop_mask):
                crop.putpixel((int(cx), int(cy)), (229, 90, 24))
        sheet.paste(crop.resize((150, 150), Image.Resampling.NEAREST), (x0, 31))
        draw.text((x0, 9), name, fill='#23241f')
        if idx > 1:
            value = score(truth[view], img[view], crop_mask)['psnr_db']
            draw.text((x0, 186), f'{value:.2f} dB in mask', fill='#23241f')
    sheet.save(dest)
    return dict(top=top, left=left, width=30, height=30, missing=int(crop_mask.sum()))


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
    fixed_atoms = dct_atoms(meta['side'], len(atoms))
    results = []
    zoom = None
    sheet_rows = []
    for kind in ('points-25', 'points-55', 'scratches', 'blocks'):
        for seed in (13, 37, 61):
            mask = mask_for(truth.shape, kind, seed)
            damaged = np.where(mask, 0., truth)
            nearest, harmonic = pk.spatial_fill(damaged, mask)
            restored, stats = pk.restore(damaged, mask, atoms)
            fixed, _ = pk.restore(damaged, mask, fixed_atoms)
            adaptive, blend = pk.restore_adaptive(damaged, mask, atoms)
            if not all(np.array_equal(im[~mask], truth[~mask]) for im in (restored, fixed, adaptive)):
                raise AssertionError('known pixels changed')
            results.append(dict(mask=kind, seed=seed, **stats,
                                nearest=score(truth, nearest, mask),
                                harmonic=score(truth, harmonic, mask),
                                learned=score(truth, restored, mask),
                                fixed_dct=score(truth, fixed, mask),
                                adaptive=score(truth, adaptive, mask),
                                validation_pixels=blend['validation_pixels'],
                                learned_weight=blend['learned_weight']))
            if seed == 13 and kind == 'blocks':
                zoom = zoom_sheet(truth, mask, [('Original', truth), ('Masked area', truth),
                                  ('Harmonic', harmonic), ('Fixed cosine', fixed), ('Learned', restored),
                                  ('Adaptive blend', adaptive)], out / 'block-detail.png')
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
                  metric='missing pixels only; 8-bit PNG values',
                  dct_atoms=len(fixed_atoms), block_detail=zoom, trials=results)
    (out / 'benchmark.json').write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    contact_sheet(sheet_rows, out / 'comparison.png')
    for kind in ('points-25', 'points-55', 'scratches', 'blocks'):
        group = [r for r in results if r['mask'] == kind]
        print(kind, *(f"{key}={np.mean([r[key]['psnr_db'] for r in group]):.2f}dB"
                      for key in ('nearest', 'harmonic', 'learned', 'fixed_dct', 'adaptive')))


if __name__ == '__main__':
    main()
