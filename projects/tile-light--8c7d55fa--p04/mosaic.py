"""Opaque sRGB display images on a fixed, top-left anchored tile grid."""
import numpy as np

# D65 sRGB primaries; normalized to unit white luminance.
XYZ = np.array([[0.4123907992659595, 0.3575843393838780, 0.1804807884018343],
                [0.2126390058715104, 0.7151686787677560, 0.0721923153607337],
                [0.0193308187155919, 0.1191947797946260, 0.9505321522496607]])
WHITE = XYZ.sum(axis=1)


def decode(code):
    code = np.asarray(code, dtype=np.float64)
    return np.where(code <= .04045, code / 12.92, ((code + .055) / 1.055) ** 2.4)


def encode(light):
    light = np.asarray(light, dtype=np.float64)
    return np.where(light <= .0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - .055)


def lab(linear_rgb):
    xyz = (linear_rgb @ XYZ.T) / WHITE
    pivot = 6/29
    f = np.where(xyz > pivot**3, np.cbrt(xyz), xyz / (3*pivot**2) + 4/29)
    x, y, z = np.moveaxis(f, -1, 0)
    return np.stack([116*y-16, 500*(x-y), 200*(y-z)], axis=-1)


def block_mean(values, block):
    h, w = values.shape[:2]
    ys, xs = np.arange(0,h,block), np.arange(0,w,block)
    area = np.minimum(block,h-ys)[:,None] * np.minimum(block,w-xs)
    total = np.add.reduceat(np.add.reduceat(values,ys,axis=0),xs,axis=1)
    return total / area[...,None]


def expand(tiles, block, shape):
    h, w = shape
    return np.repeat(np.repeat(tiles,block,axis=0),block,axis=1)[:h,:w]


def reconstruct(source, block, average, match, palette):
    if average not in {"linear","code"} or match not in {"linear","code","free"}:
        raise ValueError("unknown averaging or palette-matching space")
    if block <= 0:
        raise ValueError("block must be positive")
    centers = block_mean(source if average=="code" else decode(source), block)
    if match=="free":
        output = centers if average=="code" else encode(centers)
    else:
        target = centers
        if match != average:
            target = decode(centers) if match=="linear" else encode(centers)
        swatches = palette if match=="code" else decode(palette)
        distances = np.sum((target[:,:,None,:] - swatches)**2, axis=-1)
        output = palette[np.argmin(distances,axis=2)]
    return expand(output,block,source.shape[:2])


def direct_minimum(source, palette, block):
    """Enumerate per-pixel errors to every candidate; no centroid or distance-to-mean."""
    pixels = decode(source)
    costs = np.stack([np.mean((pixels-color)**2,axis=2) for color in decode(palette)],axis=2)
    means = block_mean(costs,block)
    winning_cost = means.min(axis=2)
    return float(expand(winning_cost,block,source.shape[:2]).mean())


def measure(source, rendered, block):
    src, out = decode(source), decode(rendered)
    y_src, y_out = src @ XYZ[1], out @ XYZ[1]
    y_error = (y_out-y_src)[:,:,None]
    tile_bias = expand(block_mean(y_error,block),block,source.shape[:2])
    # An axis difference at array index j straddles source pixels j and j+1.
    seams_x = np.diff(y_error[:,:,0],axis=1)[:,block-1::block]
    seams_y = np.diff(y_error[:,:,0],axis=0)[block-1::block,:]
    seam_count = seams_x.size + seams_y.size
    squared_lab = np.sum((lab(src)-lab(out))**2,axis=2)
    return {
        "tile_y_mae":float(np.mean(np.abs(tile_bias))),
        "linear_rgb_mse":float(np.mean((out-src)**2)),
        "resolved_de76_rms":float(np.sqrt(squared_lab.mean())),
        "seam_gradient_mae":float((np.abs(seams_x).sum()+np.abs(seams_y).sum()) / seam_count)
                            if seam_count else None,
    }
