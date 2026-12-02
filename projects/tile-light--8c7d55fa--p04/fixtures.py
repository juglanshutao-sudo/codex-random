"""Original, reproducible RGB test images. All arrays returned are 8-bit code values."""
import numpy as np


def colors(hexes):
    return np.array([list(bytes.fromhex(v)) for v in hexes.split()], dtype=np.uint8)


PALETTES = {
    "gray8": colors("000000 303030 606060 808080 a0a0a0 bcbcbc e0e0e0 ffffff"),
    "studio12": colors("111629 28334d 274348 418779 8cb59e e1cfa4 f5eace f5aa62 cf6557 834663 5f7398 9ca6b5"),
    "cube8": colors("000000 0000ff 00ff00 00ffff ff0000 ff00ff ffff00 ffffff"),
}
BLOCKS = [2,4,8,16]


def tileshape(mask, low=0, high=255):
    return np.broadcast_to(np.where(mask,high,low)[:,:,None], (*mask.shape,3)).copy().astype(np.uint8)


def horizon():
    """Dithered glass roof, sun disk and foreground tower; deliberately non-divisible dimensions."""
    y, x = np.mgrid[:65,:93]
    t = np.clip(y / 64, 0, 1)[:,:,None]
    image = np.rint((1-t)*[34,46,89] + t*[247,190,125]).astype(np.uint8)
    image[((x-62)**2 + (y-23)**2)<12**2] = [255,226,148]
    ridge = y > (42 - 10*np.sin(0.067*x) + .09*x)
    image[ridge] = [57,102,99]
    roof = y > 52-np.abs(x % 39-19)*.48
    image[roof] = [34,55,72]
    glass = (x>=14)&(x<37)&(y>23)&(y<52)
    glass_color = np.where(((x+y)%3==0)[:,:,None],[222,155,110],[62,103,139])
    image[glass] = glass_color[glass]
    image[glass & ((x%7==0)|(y%7==0))] = [34,45,64]
    return image


def fixtures(block):
    y, x = np.mgrid[:65,:93]
    yield "flat", "controls", np.full((65,93,3),128,dtype=np.uint8)
    yield "checker", "controls", tileshape((x+y)%2==0)
    yield "horizon", "scene", horizon()
    ramp = np.stack([x/92,y/64,1-x/92],axis=2)
    yield "ramp", "scene", np.rint(255*ramp).astype(np.uint8)
    field = np.stack([(2*x+y)%17<8,(x+3*y)%23<11,(x+y)%9<4],axis=2)
    yield "woven", "scene", (np.where(field,225,27)).astype(np.uint8)
    for seed in [17,41,73]:
        rng = np.random.Generator(np.random.PCG64(seed))
        indices = rng.integers(0,12,size=(65,93))
        yield f"swatches-{seed}", "random", PALETTES["studio12"][indices]
    # Exact neutral edge in an otherwise flat image; one tile offset with every possible phase.
    for phase in range(block):
        cut = (46//block)*block + phase
        yield f"edge-{phase}", "edge", tileshape(x>=cut)
