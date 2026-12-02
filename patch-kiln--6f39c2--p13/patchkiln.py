"""PatchKiln · sparse patch restoration using only observed pixels."""
import argparse
import hashlib
import json
import math
import re
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage


def fit_patch(values, known, atoms, sparsity):
    """Predict a complete patch using masked OMP with a free DC term."""
    return _fit_patch(values, known, atoms, sparsity)[0]


def _fit_patch(values, known, atoms, sparsity):
    """Return the prediction and the number of selected non-DC atoms."""
    observed = values[known]
    observed_mean = observed.mean()
    restricted = atoms[:, known]
    offsets = restricted.mean(axis=1)
    centered = restricted - offsets[:, None]
    lengths = np.linalg.norm(centered, axis=1)
    valid = lengths > 1.e-10
    target = observed - observed_mean
    residual = target.copy()
    selected = []
    coefficients = []
    for _ in range(min(sparsity, len(observed) - 1)):
        scores = np.divide(abs(centered @ residual), lengths,
                           out=np.zeros_like(lengths), where=valid)
        winner = int(scores.argmax())
        if scores[winner] < 1.e-10:
            break
        selected.append(winner)
        valid[winner] = False
        design = centered[selected].T
        coefficients = np.linalg.lstsq(design, target, rcond=1.e-8)[0]
        residual = target - design @ coefficients
    if not selected:
        return np.full_like(values, observed_mean), 0
    return observed_mean + coefficients @ (atoms[selected] - offsets[selected, None]), len(selected)


def patch_size(atoms):
    if (atoms.ndim != 2 or not atoms.size or not np.isfinite(atoms).all()
            or not np.issubdtype(atoms.dtype, np.floating)):
        raise ValueError("model requires finite floating point atoms")
    side = math.isqrt(atoms.shape[1])
    if side * side != atoms.shape[1] or not 3 <= side <= 15 or side % 2 == 0:
        raise ValueError("patch size must be odd, square, and 3..15")
    return side


def spatial_fill(image, missing):
    """Nearest observed pixel and a discrete harmonic (Jacobi) estimate."""
    indices = ndimage.distance_transform_edt(missing, return_distances=False, return_indices=True)
    nearest = image[tuple(indices)]
    field = nearest.copy()
    kernel = np.array([[0., .25, 0.], [.25, 0., .25], [0., .25, 0.]])
    for _ in range(180):
        updated = ndimage.convolve(field, kernel, mode='nearest')[missing]
        change = np.max(abs(updated - field[missing]), initial=0.)
        field[missing] = updated
        if change <= .0001:
            break
    return nearest, field


def starts(length, side, stride):
    positions = list(range(0, length - side + 1, stride))
    if positions[-1] != length - side:
        positions.append(length - side)
    return positions


def restore(image, missing, atoms, sparsity=None):
    side = patch_size(atoms)
    if image.ndim != 2 or image.shape != missing.shape or missing.dtype != bool:
        raise ValueError("require same-sized grayscale image and binary mask")
    if min(image.shape) < side:
        raise ValueError("image dimensions must be at least the model patch size")
    if not np.isfinite(image).all() or np.min(image) < 0 or np.max(image) > 1:
        raise ValueError("image values must be finite and in [0, 1]")
    if sparsity is None:
        sparsity = min(3, len(atoms))
    if not 1 <= sparsity <= len(atoms):
        raise ValueError("sparsity must be in [1, number of atoms]")
    if missing.all():
        raise ValueError("at least one observed pixel is required")
    stats = dict(missing_pixels=int(missing.sum()), patch_estimates=0, model_patches=0,
                 intercept_only_patches=0, fallback_pixels=0)
    if not missing.any():
        return image.copy(), stats

    estimates = np.zeros(image.shape)
    weights = np.zeros(image.shape)
    taper = 1. + np.minimum(np.arange(side), np.arange(side)[::-1])
    window = np.outer(taper, taper)
    stride = max(1, side // 2)
    for y in starts(image.shape[0], side, stride):
        for x in starts(image.shape[1], side, stride):
            region = np.s_[y:y + side, x:x + side]
            known = ~missing[region].ravel()
            count = int(known.sum())
            if count < max(3, side) or known.all():
                continue
            guess, atom_count = _fit_patch(image[region].ravel(), known, atoms, sparsity)
            estimates[region] += np.clip(guess.reshape(side, side), 0., 1.) * window
            weights[region] += window
            stats['patch_estimates'] += 1
            stats['model_patches' if atom_count else 'intercept_only_patches'] += 1
    fallback = missing & (weights == 0)
    stats['fallback_pixels'] = int(fallback.sum())
    result = image.copy()
    if fallback.any():
        result[fallback] = spatial_fill(image, missing)[1][fallback]
    supported = missing & ~fallback
    result[supported] = estimates[supported] / weights[supported]
    return result, stats


def restore_adaptive(image, missing, atoms, sparsity=None):
    """Estimate a global blend from pseudo-holes on observed pixels."""
    learned, stats = restore(image, missing, atoms, sparsity)
    stats.update(validation_pixels=0, learned_weight=1.)
    if not missing.any():
        return learned, stats

    # Translate the actual mask to preserve its geometry. For dense masks,
    # use a spaced subset of tiles so validation doesn't hide most observations.
    height, width = image.shape
    pseudo = np.roll(missing, (height // 2, width // 2), axis=(0, 1)) & ~missing
    if np.count_nonzero(pseudo) > max(80, (~missing).sum() // 6):
        yy, xx = np.ogrid[:height, :width]
        pseudo &= (yy // 12 + 3 * (xx // 12)) % 4 == 0
    if not pseudo.any() or (missing | pseudo).all():
        return learned, stats

    folded_mask = missing | pseudo
    held_input = np.where(folded_mask, 0., image)
    held_learned, _ = restore(held_input, folded_mask, atoms, sparsity)
    held_spatial = spatial_fill(held_input, folded_mask)[1][pseudo]
    delta = held_learned[pseudo] - held_spatial
    denom = float(delta @ delta)
    weight = 0. if denom < 1e-12 else float(np.clip(delta @ (image[pseudo] - held_spatial) / denom, 0., 1.))
    _, harmonic = spatial_fill(image, missing)
    combined = image.copy()
    combined[missing] = weight * learned[missing] + (1. - weight) * harmonic[missing]
    stats.update(validation_pixels=int(pseudo.sum()), learned_weight=weight)
    return combined, stats


def read_image(path):
    with Image.open(path) as im:
        if im.mode not in ('L', 'RGB'):
            raise ValueError("image must be 8-bit grayscale L or RGB")
        return np.asarray(im.convert('L'), dtype=float) / 255.


def read_mask(path):
    with Image.open(path) as im:
        if im.mode not in ('1', 'L'):
            raise ValueError("mask must be a binary 1-bit or 8-bit grayscale image")
        array = np.asarray(im.convert('L'))
    if not np.isin(array, [0, 255]).all():
        raise ValueError("mask must have black=known and white=missing pixels only")
    return array == 255


def save_png(array, path):
    Image.fromarray(np.rint(np.clip(array, 0, 1) * 255).astype('uint8')).save(path, format='PNG')


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def train(path, side=5, count=32, samples=2000, seed=17):
    from sklearn.decomposition import MiniBatchDictionaryLearning
    from threadpoolctl import threadpool_limits

    image = read_image(path)
    if not 3 <= side <= 15 or side % 2 == 0 or min(image.shape) < side:
        raise ValueError("training image must fit an odd patch of size 3..15")
    if not 2 <= count <= 512 or samples < count or samples > 50000:
        raise ValueError("require 2..512 atoms and atoms <= samples <= 50000")
    windows = np.lib.stride_tricks.sliding_window_view(image, (side, side))
    rng = np.random.default_rng(seed)
    size = min(samples, windows.shape[0] * windows.shape[1])
    if size < count:
        raise ValueError("not enough distinct training patches")
    ids = rng.choice(windows.shape[0] * windows.shape[1], size=size, replace=False)
    patches = windows[ids // windows.shape[1], ids % windows.shape[1]].reshape(size, -1)
    patches -= patches.mean(axis=1, keepdims=True)
    norms = np.linalg.norm(patches, axis=1)
    patches = patches[norms > .05] / norms[norms > .05, None]
    if len(patches) < count:
        raise ValueError("not enough textured patches")
    learner = MiniBatchDictionaryLearning(n_components=count, alpha=.13, batch_size=128,
                                          max_iter=16, random_state=seed, fit_algorithm='cd')
    with threadpool_limits(limits=1):
        learner.fit(patches)
    return learner.components_, dict(format=1, side=side, count=count, seed=seed,
                                    patches=len(patches), train_sha256=file_hash(path))


def load_model(path):
    with np.load(path, allow_pickle=False) as model:
        atoms = model['atoms']
        meta = json.loads(str(model['metadata'].item()))
    side = patch_size(atoms)
    if not isinstance(meta, dict) or meta.get('format') != 1 or meta.get('side') != side or meta.get('count') != len(atoms):
        raise ValueError("model metadata does not match atoms")
    if not re.fullmatch(r'[0-9a-f]{64}', str(meta.get('train_sha256', ''))):
        raise ValueError("model requires a training SHA-256 digest")
    return atoms, meta


def atomic_output(path, operation):
    dest = Path(path)
    with tempfile.NamedTemporaryFile(dir=dest.parent, prefix='.' + dest.name + '-', delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        operation(temporary)
        temporary.replace(dest)
    finally:
        temporary.unlink(missing_ok=True)


def save_model(path, atoms, meta):
    def write(temp):
        with temp.open('wb') as stream:
            np.savez_compressed(stream, atoms=atoms, metadata=json.dumps(meta, sort_keys=True))
    atomic_output(path, write)


def main():
    p = argparse.ArgumentParser(description='Train a grayscale texture dictionary or restore masked pixels.')
    sub = p.add_subparsers(dest='task', required=True)
    t = sub.add_parser('train', help='learn atoms from a separate clean photograph')
    t.add_argument('photo', type=Path)
    t.add_argument('model', type=Path)
    t.add_argument('--side', type=int, default=5)
    t.add_argument('--atoms', type=int, default=32)
    t.add_argument('--samples', type=int, default=2000)
    t.add_argument('--seed', type=int, default=17)
    r = sub.add_parser('restore', help='write an 8-bit grayscale PNG; white mask pixels are missing')
    for name in ('photo', 'mask', 'model', 'output'):
        r.add_argument(name, type=Path)
    r.add_argument('--sparsity', type=int, help='default: up to 3 available atoms')
    r.add_argument('--blend', choices=('off', 'auto'), default='off',
                   help='auto: mix learned and harmonic fills using observed-pixel validation')
    args = p.parse_args()
    try:
        if args.task == 'train':
            if args.model.resolve() == args.photo.resolve():
                raise ValueError("choose a separate model output")
            atoms, meta = train(args.photo, args.side, args.atoms, args.samples, args.seed)
            save_model(args.model, atoms, meta)
            result = meta
        else:
            if args.output.resolve() in {a.resolve() for a in (args.photo, args.mask, args.model)}:
                raise ValueError("choose a separate PNG output")
            atoms, meta = load_model(args.model)
            runner = restore_adaptive if args.blend == 'auto' else restore
            restored, result = runner(read_image(args.photo), read_mask(args.mask), atoms, args.sparsity)
            atomic_output(args.output, lambda temp: save_png(restored, temp))
            result.update(model_sha256=file_hash(args.model), train_sha256=meta['train_sha256'],
                          output_sha256=file_hash(args.output))
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, EOFError, zipfile.BadZipFile) as err:
        p.exit(2, f"patchkiln: {err}\n")


if __name__ == '__main__':
    main()
