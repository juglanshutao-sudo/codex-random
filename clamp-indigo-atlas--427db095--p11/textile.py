"""A folded packet with an anisotropic, bounded dye front. Coordinates: top-left."""
from dataclasses import dataclass
from math import isfinite
import numpy as np
from PIL import Image


BOARDS = {
    "sill": [(0.11,0.14),(0.82,0.14),(0.82,0.86),(0.11,0.86)],
    "drift": [(0,0),(0.99,0),(0.20,1),(0,1)],
}
RGB = [(244,238,217),(214,221,207),(151,180,178),(92,135,150),
       (48,91,119),(28,60,90),(19,37,66)]
LEVELS = [0,0.09,0.25,0.43,0.64,0.83,1]


@dataclass(frozen=True)
class Setup:
    cols: int = 5
    rows: int = 3
    pitch: float = 48
    px: int = 192

    def __post_init__(self):
        if not (1 <= self.cols <= 8 and 1 <= self.rows <= 8):
            raise ValueError("cols and rows must be 1..8")
        if not isfinite(self.pitch) or not 12 <= self.pitch <= 72:
            raise ValueError("pitch must be 12..72 mm")
        if not 32 <= self.px <= 384:
            raise ValueError("pixels per panel must be 32..384")


def layer(cfg, row, col):
    # Accordion along x, then along y. Each successive folded row reverses the x packet.
    return row*cfg.cols + (col if row % 2 == 0 else cfg.cols-1-col)


def inside_distance(x,y,points):
    """Signed inward distance to the closest edge of a convex clockwise screen polygon."""
    distances=[]
    for (a,b),(c,d) in zip(points,points[1:]+points[:1]):
        distances.append(((c-a)*(y-b)-(d-b)*(x-a))/np.hypot(c-a,d-b))
    return np.minimum.reduce(distances)


def field(cfg, board, dose, z):
    if not isfinite(dose) or not 0 <= dose <= 5:
        raise ValueError("dose must be finite and within 0..5")
    if board not in (*BOARDS,'open','sealed'):
        raise ValueError("unknown board")
    t = np.linspace(0,1,cfg.px)
    x,y = np.meshgrid(t,t)
    if board=='sealed':
        return np.zeros_like(x)
    edge = np.minimum.reduce([x,1-x,y,1-y])
    envelope = np.sin(np.pi*x)*np.sin(np.pi*y)
    skin = min(z, cfg.cols*cfg.rows-1-z)
    # Irregular capillary pathways. The z-dependent term vanishes on shared fold lines.
    def fibre(a,b):
        return (0.54*np.sin(23*a+8*b+1.4*np.sin(12*b)) +
                0.27*np.sin(57*b-17*a+2*np.sin(16*a)) +
                0.13*np.cos(133*a+38*b)+0.06*np.sin(297*b-35*a))
    drift = 0.037*(fibre(x,y)+0.34*envelope*np.cos(11*y+0.73*z))
    u = x+drift
    v = y+0.037*fibre(y+0.2,x)
    resistance = np.maximum(0,inside_distance(u,v,BOARDS[board])) if board in BOARDS else 0
    # Fold edges communicate with bath. Faces introduce a second route; buried layers have a delay.
    face = 0.045 + 0.021*skin
    travel = (np.minimum(edge,face)+4.3*resistance)*cfg.pitch/48
    rate = 1+0.19*fibre(y,x)+0.11*envelope*np.sin(z+19*x+6*y)
    available = np.maximum(0, dose*0.155*rate-travel)
    return 1-np.exp(-available/0.098)


def unfold(cfg,board,dose):
    out = np.empty((cfg.px*cfg.rows,cfg.px*cfg.cols))
    for r in range(cfg.rows):
        for c in range(cfg.cols):
            values = field(cfg,board,dose,layer(cfg,r,c))
            if c%2:
                values = values[:,::-1]
            if r%2:
                values = values[::-1,:]
            n=cfg.px
            out[r*n:(r+1)*n,c*n:(c+1)*n]=values
    return out


def textile(amount):
    h,w=amount.shape
    rng=np.random.default_rng(110427)
    # A restrained two-thread plain weave on the *open* cloth.
    y,x=np.ogrid[:h,:w]
    warp = np.cos(x*np.pi/1.75 + 0.16*np.sin(y/17))
    weft = np.cos(y*np.pi/1.84 + 0.21*np.cos(x/37))
    relief = 2.6*warp + 2.3*weft + 1.7*warp*weft + rng.normal(0,1.4,(h,w))
    channels = [np.interp(amount,LEVELS,[c[k] for c in RGB])+relief for k in range(3)]
    return Image.fromarray(np.clip(np.stack(channels,axis=2),0,255).astype('uint8'))
