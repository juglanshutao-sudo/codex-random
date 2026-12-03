"""Exemplar quilting, with an explicit common corner for L-shaped cuts."""
from dataclasses import dataclass
import math
import random
import numpy as np


@dataclass
class Settings:
    width: int = 320
    height: int = 224
    block: int = 48
    overlap: int = 14
    seed: int = 731
    candidates: int = 72
    tolerance: float = 0.12

    def check(self, src):
        if not all(type(v) is int for v in (self.width,self.height,self.block,self.overlap,self.seed,self.candidates)):
            raise ValueError("sizes, candidates and seed must be integers")
        if not 2 <= self.block <= min(256, *src.shape[:2]):
            raise ValueError("block must be 2..256 and fit the sample")
        if not 1 <= self.overlap <= self.block // 2:
            raise ValueError("overlap must be 1..half the block")
        if not all(1 <= n <= 2048 for n in (self.width,self.height)):
            raise ValueError("each output axis must be 1..2048")
        if not 1 <= self.candidates <= 512 or not isinstance(self.tolerance,(int,float)) or not 0 <= self.tolerance <= 2:
            raise ValueError("candidates must be 1..512 and tolerance 0..2")
        if len(self.grid()[0])*len(self.grid()[1]) > 4096:
            raise ValueError("too many placements (limit 4096); increase block or reduce output")

    def grid(self):
        step = self.block - self.overlap
        def starts(length):
            return range(0, 1 + max(0,math.ceil((length-self.block)/step))*step, step)
        return starts(self.width), starts(self.height)


def from_end(energy):
    """Cost of a path from each pixel to the last row, with 3-way steps."""
    cost = energy.astype(np.int64).copy()
    offsets = np.zeros(energy.shape, np.int8)
    cols = energy.shape[1]
    options = np.full((3, cols), 2**58, np.int64)
    for row in range(len(cost)-2,-1,-1):
        below = cost[row+1]
        options[0] = below                 # deterministic ties favor staying put
        options[1,1:] = below[:-1]
        options[2,:-1] = below[1:]
        direction = options.argmin(axis=0)
        offsets[row] = np.choose(direction, (0,-1,1))
        cost[row] += options.min(axis=0)
    return cost, offsets


def follow(offsets, row, col):
    path = [col]
    for r in range(row,len(offsets)-1):
        col += int(offsets[r,col])
        path.append(col)
    return np.array(path)


def cut(energy, overlap, left, top, straight=False):
    """Mask, energy sum and path length. The cut samples belong to the new patch."""
    h,w = energy.shape
    mask = np.ones((h,w), bool)
    if not left and not top:
        return mask, 0, 0
    mid = overlap // 2
    if not straight:
        if left:
            vc, vo = from_end(energy[:,:overlap])
        if top:
            hc, ho = from_end(energy[:overlap,:].T)
    joint = 0
    if left and top:
        diag = np.arange(overlap)
        joint = mid if straight else int((vc[diag,diag]+hc[diag,diag]-energy[diag,diag]).argmin())
        mask[:joint,:joint] = False
    total = length = 0
    if left:
        start = joint if top else (mid if straight else int(vc[0].argmin()))
        v = np.full(h-joint,start) if straight else follow(vo,joint,start)
        mask[joint:] &= np.arange(w) >= v[:,None]
        total += int(energy[np.arange(joint,h),v].sum())
        length += len(v)
    if top:
        start = joint if left else (mid if straight else int(hc[0].argmin()))
        p = np.full(w-joint,start) if straight else follow(ho,joint,start)
        mask[:,joint:] &= np.arange(h)[:,None] >= p
        total += int(energy[p,np.arange(joint,w)].sum())
        length += len(p)
    if left and top:
        total -= int(energy[joint,joint])
        length -= 1
    return mask,total,length


def squared(a,b):
    d = a.astype(np.int32) - b
    return (d*d).sum(axis=2)


def select(src, canvas, x,y, cfg,rng):
    b,o = cfg.block,cfg.overlap
    ny,nx = src.shape[0]-b+1,src.shape[1]-b+1
    if not (x or y):
        return rng.randrange(nx), rng.randrange(ny)
    ranked = []
    for i in rng.sample(range(nx*ny),min(nx*ny,cfg.candidates)):
        sy,sx = divmod(i,nx)
        patch = src[sy:sy+b,sx:sx+b]
        score = 0
        if x:
            score += int(squared(canvas[:,:o],patch[:,:o]).sum())
        if y:
            offset = o if x else 0
            score += int(squared(canvas[:o,offset:],patch[:o,offset:]).sum())
        ranked.append((score,sx,sy))
    limit = min(ranked)[0]*(1+cfg.tolerance)
    _,sx,sy = rng.choice([item for item in ranked if item[0]<=limit])
    return sx,sy


def render(src,cfg,placements=None, straight=False, guide=None, strength=0):
    cfg.check(src)
    xs,ys=cfg.grid()
    b,o=cfg.block,cfg.overlap
    shape = (ys[-1]+b,xs[-1]+b)
    pixels=np.zeros((*shape,3),np.uint8)
    owner=np.full(shape,-1,np.int32)
    assigned_guide = np.zeros(shape, np.uint8) if guide is not None else None
    rng=random.Random(cfg.seed)
    records=[]
    metrics = dict(cut_ssd=0, straight_ssd_on_same_overlap=0, cut_samples=0,
                   straight_samples_on_same_overlap=0)
    if placements is not None and len(placements)!=len(xs)*len(ys):
        raise ValueError("placement count differs from layout")
    for y in ys:
        for x in xs:
            i = len(records)
            canvas = pixels[y:y+b,x:x+b]
            if placements is None:
                sx,sy=select(src,canvas,x,y,cfg,rng)
            else:
                px,py,sx,sy = placements[i]
                if (px,py)!=(x,y) or any(type(v) is not int for v in (px,py,sx,sy)) or not (0<=sx<=src.shape[1]-b and 0<=sy<=src.shape[0]-b):
                    raise ValueError(f"invalid placement {i}")
            patch=src[sy:sy+b,sx:sx+b]
            energy=squared(canvas,patch)
            objective = energy
            if guide is not None:
                old_guide = assigned_guide[y:y+b, x:x+b]
                incoming_guide = guide[sy:sy+b, sx:sx+b]
                # A full white pixel costs strength times the worst possible RGB SSD.
                penalty = np.maximum(old_guide, incoming_guide).astype(np.int64)
                objective = energy + penalty * (3*255*strength)
            keep,cost,n=cut(objective,o,x>0,y>0,straight)
            if straight:
                base,m=cost,n
            else:
                _,base,m=cut(objective,o,x>0,y>0,True)
            metrics['cut_ssd']+=cost
            metrics['cut_samples']+=n
            metrics['straight_ssd_on_same_overlap']+=base
            metrics['straight_samples_on_same_overlap']+=m
            if guide is not None:
                old_guide[keep] = incoming_guide[keep]
            canvas[keep]=patch[keep]
            owner[y:y+b,x:x+b][keep]=i
            records.append([x,y,sx,sy])
    sl=np.s_[:cfg.height,:cfg.width]
    return pixels[sl].copy(),owner[sl].copy(),records,metrics


def coordinates(owner,placements):
    table=np.asarray(placements,np.int32)
    y,x=np.indices(owner.shape,dtype=np.int32)
    dx,dy,sx,sy=table[owner].transpose(2,0,1)
    return x-dx+sx, y-dy+sy


def edges(rgb,owner):
    """Each right/down edge counted once. Cost is absolute RGB/channel."""
    mask=np.zeros(owner.shape,bool)
    total = count = 0
    for axis in (0,1):
        a=np.swapaxes(rgb,0,axis)
        ids=np.swapaxes(owner,0,axis)
        cross=ids[1:]!=ids[:-1]
        total+=int(np.abs(a[1:].astype(np.int16)-a[:-1])[cross].sum())
        count+=int(cross.sum())
        np.swapaxes(mask,0,axis)[1:] |= cross
    return mask,{'edges':count,'mean_abs_channel_jump':round(total/(3*count),4) if count else None}
