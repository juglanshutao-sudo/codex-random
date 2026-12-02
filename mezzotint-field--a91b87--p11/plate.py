"""An original three-region tide-flat plate and its subtractive burr field."""
import numpy as np
from scipy import ndimage as ndi


def tide_drawing(width, height, seed):
    """Build a continuous light study and a region index for each pixel."""
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((height, width), dtype=np.float32)
    scale = min(width, height)
    x = (xx - .5 * width) / scale
    y = (yy - .5 * height) / scale
    horizon = -.18 + .009 * np.sin(x * 5 + rng.uniform(-2, 2))
    light = np.exp(-((x + .38) / .37)**2)
    sky = .025 + .16 * np.exp(-((y - horizon) / .13)**2) * (.4 + .6 * light)
    tide = .035 + .16 * np.exp(-((y - horizon) / .18)**2) * (.48 + .52 * light)

    # Distant channels converge at the tideline. Broken glints follow their banks.
    for center in np.linspace(0, .76, 39)**1.85:
        bend = .008 + center * .065
        bank = horizon + center + bend * np.sin(7*x + rng.uniform(-3, 3))
        bank += bend * .22 * np.sin(19*x + 8*center)
        line = np.exp(-((y - bank) / (.0014 + .005*center))**2)
        glint = np.maximum(0, np.cos(12*x + 4*np.sin(6*x + center) + rng.uniform(-3, 3)))
        tide += (.03 + .22*glint**3) * line
    water = y >= horizon
    target = np.where(water, tide, sky)
    region = water.astype(np.uint8)  # 0 sky / 1 shoal / 2 shell

    # Hinge is embedded in a contact shadow. Work in a tilted polar frame.
    hinge_x = rng.uniform(.015, .095)
    hinge_y = .275
    dx, dy = x - hinge_x, y - hinge_y
    shade = np.exp(-((dx - .085) / .32)**2 - ((dy + .006 - .08*dx) / .031)**2)
    target *= 1 - .87*shade
    tilt = rng.uniform(-.23, -.12)
    u = dx*np.cos(tilt) + dy*np.sin(tilt)
    v = dx*np.sin(tilt) - dy*np.cos(tilt)
    angle = np.arctan2(u, v)
    radius = np.hypot(u, v)
    fan = np.abs(angle) < 1.19
    count = int(rng.integers(19, 24))
    rib_phase = count * np.pi / 1.19 * (angle + .018*np.sin(3*angle)
                                          + .014*np.sin(11*radius + angle))
    rib = .5 + .5*np.cos(rib_phase)
    edge = .62 * (1 - .17*(angle/1.19)**2) + .014*(rib**.65)
    shell = fan & (radius <= edge)
    frac = np.clip(radius / np.maximum(edge, .25), 0, 1)
    lip = np.exp(-((frac - .973) / .013)**2)
    flank = .50 + .23*np.cos(angle + .9) - .16*angle
    ridge = .22*np.sin(rib_phase) + .09*(rib**2)
    growth_phase = 2*np.pi * (26*frac + 1.7*frac**2 + .23*np.sin(rib_phase))
    growth = np.maximum(0, np.cos(growth_phase))**9
    # Uneven growth bands and radial striae lift from the interior towards the lip.
    fleck = np.cos(4.8*rib_phase + .7*np.sin(20*frac)) * .025
    patina = .07*np.sin(25*frac + 2*np.sin(3*angle)) + .045*np.sin(33*angle + frac)
    interior = (.27 + .73*np.sqrt(frac)) * (flank + ridge + patina + fleck)
    interior += (.045 + .075*frac)*growth + .17*lip
    interior *= 1 - .34*np.exp(-((frac - .88)/.055)**2)
    # The two asymmetrical auricles have their own horizontal growth lines.
    auricle = (np.abs(u + .02) <= .165) & (v >= -.018) & (v <= .074 - .21*np.abs(u))
    ear_value = .33 + .075*np.sin(440*v + 4*u) + .15*np.cos(17*u)
    target = np.where(auricle, ear_value, target)
    target = np.where(shell, interior, target)
    region[shell | auricle] = 2
    return np.clip(target, 0, 1), region


class Plate:
    """Construct one rocked ground; every proof reuses its immutable tooth geometry."""
    def __init__(self, width, height, seed, gains=(1., 1., 1.)):
        target, region = tide_drawing(width, height, seed)
        rng = np.random.default_rng(np.random.SeedSequence([seed, 191]))
        radius = max(1, round(min(width, height) / 300))
        axis = np.arange(-radius, radius + 1)
        disk = axis[:, None]**2 + axis[None, :]**2 <= radius**2
        occupied = np.zeros((height, width), dtype=bool)
        for _ in range(3):
            eligible = ~ndi.maximum_filter(occupied, footprint=disk)
            darts = rng.permutation(height * width).reshape(height, width)
            darts[~eligible] = -1
            occupied |= eligible & (darts == ndi.maximum_filter(darts, footprint=disk))
        # Nearest-burr cells share the same scrape history throughout a series.
        iy, ix = ndi.distance_transform_edt(~occupied, return_distances=False,
                                            return_indices=True)
        ids = np.zeros_like(region, dtype=np.int32)
        ids[occupied] = np.arange(occupied.sum(), dtype=np.int32)
        self.cells = ids[iy, ix]
        self.tooth_count = int(occupied.sum())
        self.radius = radius
        self.centers = occupied
        self.target = (target * np.asarray(gains)[region])[occupied]
        self.tooth_regions = region[occupied]
        self.hardness = rng.random(self.tooth_count, dtype=np.float32)
        self.paper = np.clip(rng.normal(.972, .01, (height, width)), .92, 1)
        self.dark = rng.uniform(.045, .078, self.tooth_count)
        self.region = region

    def impression(self, exposure, muted_region=None):
        """Return a single-channel impression and the count of completely lifted burrs."""
        scrape = exposure * self.target
        if muted_region is not None:
            scrape[self.tooth_regions == muted_region] *= .2
        cut = np.clip(scrape, 0, 1)
        # Local polished fraction is continuous; individual teeth also break free.
        partial = np.clip(cut * (1.28 - .56*self.hardness), 0, 1)
        freed = (cut > 0) & (self.hardness < cut**3 * .73)
        lift = np.where(freed, 1., partial**1.18)
        light = (self.dark + (1 - self.dark)*lift)[self.cells]
        light = .22*light + .78*ndi.gaussian_filter(light, 1.24*self.radius)
        tone = np.rint(255*self.paper*light).astype(np.uint8)
        return tone, int(np.count_nonzero(freed | (partial >= 1)))
