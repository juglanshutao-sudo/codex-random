"""Reduction press. Coordinates in target images refer to the paper face."""
from dataclasses import dataclass
from itertools import permutations
import numpy as np

PAPER = (248, 239, 213)

@dataclass(frozen=True)
class Ink:
    name: str
    rgb: tuple
    opacity: float

INKS = (Ink("ochre", (239, 178, 91), .84),
        Ink("clay", (210, 98, 67), .85),
        Ink("estuary", (73, 147, 146), .87),
        Ink("midnight", (35, 52, 57), .94))

def coat(paper, ink, coverage=1.0):
    """Coverage-interpolated film: body colour plus a transmitted substrate term."""
    base = np.asarray(paper, dtype=float)
    body = np.array(ink.rgb) * (.68 + .32 * base / 255.)
    alpha = np.asarray(coverage) * ink.opacity
    return base + np.expand_dims(alpha, -1) * (body - base)

def palette(inks, paper=PAPER):
    colours = [np.array(paper, dtype=float)]
    for ink in inks:
        colours.append(coat(colours[-1], ink))
    return np.array(colours)

def fit(target, inks, reserved=None):
    """Exact squared-RGB objective; per-cell constraints -1/free, 0/paper, k/final."""
    image = np.asarray(target, dtype=float)
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("target must be RGB")
    if not 2 <= len(inks) <= 5:
        raise ValueError("use 2–5 inks")
    if reserved is None:
        reserved = np.full(image.shape[:2], -1)
    if reserved.shape != image.shape[:2] or not np.isin(reserved, (-1, 0, len(inks))).all():
        raise ValueError("invalid paper/final constraints")
    keys, inverse, counts = np.unique(np.column_stack((image.reshape(-1,3),reserved.ravel())),
                                      axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.reshape(-1)
    best = None
    for order in permutations(inks):
        vals = palette(order)
        dists = ((keys[:, None, :3] - vals[None, :, :])**2).sum(axis=2)
        stops = dists.argmin(axis=1)
        locked = keys[:, 3] >= 0
        stops[locked] = keys[locked,3].astype(int)
        score = float(dists[np.arange(len(keys)), stops] @ counts)
        if best is None or score < best[0]:
            best = score, order, stops[inverse].reshape(image.shape[:2]).astype('uint8')
    return best

def reductions(stops, stages):
    relief = np.ones(stops.shape, dtype=bool)
    for stage in range(1, stages + 1):
        removed = relief & (stops < stage)
        relief = relief & ~removed
        yield removed, relief

def shift(field, dx, dy):
    h, w = field.shape
    out = np.zeros_like(field)
    if abs(dx) < w and abs(dy) < h:
        out[max(0,dy):min(h,h+dy),max(0,dx):min(w,w+dx)] = field[max(0,-dy):min(h,h-dy),max(0,-dx):min(w,w-dx)]
    return out

def soften_single_cells(stops,target,inks,locked,budget):
    """Merge isolated interior cells into a 3/4-majority within a local RGB² budget."""
    result=stops.copy()
    if budget<=0 or min(result.shape)<3:return result,0
    swatches=palette(inks)
    yy,xx=np.indices((result.shape[0]-2,result.shape[1]-2))
    target=target[1:-1,1:-1].astype(float)
    centre=result[1:-1,1:-1]
    touched=0
    # Two parities: simultaneous edits never share an edge within one pass.
    for parity in range(2):
        neighbours=np.stack([result[:-2,1:-1],result[2:,1:-1],result[1:-1,:-2],result[1:-1,2:]])
        singleton=np.all(neighbours!=centre,axis=0)&~locked[1:-1,1:-1]&((xx+yy)%2==parity)
        proposed=np.sort(neighbours,axis=0)[1]
        majority=(neighbours==proposed).sum(axis=0)>=3
        cost=lambda depths:((swatches[depths]-target)**2).sum(axis=2)
        accept=singleton&majority&(cost(proposed)-cost(centre)<=budget)
        touched+=int(accept.sum())
        centre[accept]=proposed[accept]
    return result,touched
