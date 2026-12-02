"""Finite cylindrical mirror on a horizontal sheet. All lengths are millimetres."""
from dataclasses import dataclass
import math
import numpy as np

STATUS = ("visible", "miss_mirror", "below_base", "above_rim", "miss_ground", "outside_print_area")
PAGES = {"a4": (297., 210.), "a3": (420., 297.), "letter": (279.4, 215.9)}
# Reserve two bands for the ruler, paper name and instructions.
SIDE, HEADER, FOOTER = 6., 17., 16.


@dataclass(frozen=True)
class Setup:
    radius: float = 27.
    mirror_height: float = 82.
    distance: float = 255.
    eye_height: float = 180.
    aim: float = 32.
    frame_width: float = 36.
    page_width: float = 297.
    page_height: float = 210.
    center_x: float = 148.5
    center_y: float = 61.

    def __post_init__(self):
        if not all(math.isfinite(v) and 0 < v <= 10000 for v in vars(self).values()):
            raise ValueError("几何长度必须是 (0, 10000] 内的有限毫米值")
        if self.distance <= self.radius or self.eye_height <= self.aim:
            raise ValueError("眼距须大于半径，眼高须高于取景中心")
        if (self.center_x-self.radius < SIDE or self.center_x+self.radius > self.page_width-SIDE
                or self.center_y-self.radius < HEADER or self.center_y+self.radius > self.page_height-FOOTER):
            raise ValueError("镜筒定位圈必须完整落在纸张工作区内")

    @property
    def frame(self):
        distance = self.distance - self.radius
        drop = self.eye_height - self.aim
        length = math.hypot(distance, drop)
        # Camera forward has (y,z) = (-c,-s). Screen-up has (y,z) = (-s,c).
        return length, distance / length, drop / length

    def printable(self, x, y):
        return ((x >= SIDE) & (x <= self.page_width-SIDE)
                & (y >= HEADER) & (y <= self.page_height-FOOTER))


def paper_to_screen(s, x, y):
    """Solve stationary horizontal path length, then project contact onto eye plane.

    x,y are absolute page coordinates. Return centred screen u,v (v points up),
    valid side-wall bit and contact height. Supports broadcast arrays.
    """
    x, y = np.broadcast_arrays(np.asarray(x, float)-s.center_x, np.asarray(y, float)-s.center_y)
    rho = np.hypot(x, y)
    alpha = np.arctan2(abs(x), y)
    safe_rho = np.maximum(rho, s.radius)
    lo = np.maximum(0., alpha-np.arccos(s.radius/safe_rho))
    hi = np.minimum(alpha, math.acos(s.radius/s.distance))
    valid = (rho > s.radius) & (lo <= hi)
    # Both cosines of incidence must be positive. On that common visible arc
    # the tangential derivative is monotone. Compare its sign by bisection.
    for _ in range(27):
        phi = (lo+hi)*.5
        sn, cs = np.sin(phi), np.cos(phi)
        delta = alpha-phi
        ex = s.radius*sn
        ey = s.distance-s.radius*cs
        eye_leg = np.hypot(ex, ey)
        p_sin = rho*np.sin(delta)
        paper_leg = np.hypot(p_sin, rho*np.cos(delta)-s.radius)
        left = s.distance*sn*paper_leg < p_sin*eye_leg
        lo, hi = np.where(left, phi, lo), np.where(left, hi, phi)
    z = s.eye_height*paper_leg/(paper_leg+eye_leg)
    valid &= (z > 0.) & (z <= s.mirror_height)
    length, c, sine = s.frame
    ez = s.eye_height-z
    depth = c*ey+sine*ez
    u = length*np.sign(x)*ex/depth
    v = length*(sine*ey-c*ez)/depth
    return u, v, valid, z


def screen_to_paper(s, u, v):
    """Independent eye-ray intersection and vector reflection. No inverse solver."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    length, c, sine = s.frame
    dx, dy, dz = u, -length*c-v*sine, -length*sine+v*c
    a = dx*dx+dy*dy
    b = s.distance*dy
    cc = s.distance**2-s.radius**2
    disc = b*b-a*cc
    # Rationalized nearest positive root, including only frontward incidence.
    with np.errstate(divide="ignore", invalid="ignore"):
        t = cc / (-b + np.sqrt(np.maximum(0.,disc)))
        mx, my, z = t*dx, s.distance+t*dy, s.eye_height+t*dz
        nx, ny = mx/s.radius, my/s.radius
        twice_dot = 2*(dx*nx+dy*ny)
        f = -z/dz
        x = s.center_x+mx+f*(dx-twice_dot*nx)
        y = s.center_y+my+f*(dy-twice_dot*ny)
    status = np.select(
        [(disc <= 0) | (b >= 0) | ~np.isfinite(t), z <= 0., z > s.mirror_height,
         (dz >= 0.) | ~np.isfinite(f), ~s.printable(x,y)],
        [1,2,3,4,5], default=0).astype(np.uint8)
    return x, y, status


def bilinear(pixels, x, y):
    """Continuous pixel coordinates; integer values name pixel centres."""
    height, width = pixels.shape[:2]
    x = np.clip(np.nan_to_num(x), 0, width-1)
    y = np.clip(np.nan_to_num(y), 0, height-1)
    i, j = x.astype(int), y.astype(int)
    a, b = (x-i)[:,None], (y-j)[:,None]
    i2, j2 = np.minimum(i+1, width-1), np.minimum(j+1, height-1)
    return np.rint((1-b)*((1-a)*pixels[j,i]+a*pixels[j,i2])
                   + b*((1-a)*pixels[j2,i]+a*pixels[j2,i2])).astype(np.uint8)
