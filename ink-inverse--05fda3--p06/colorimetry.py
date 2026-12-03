"""D50/2° Lab and CIEDE2000 (kL=kC=kH=1). Arrays end in three channels."""
import numpy as np

# Bradford-adapted, linear sRGB to XYZ D50, normalized Y=1.
RGB_XYZ = np.array([[.4360747, .3850649, .1430804],
                    [.2225045, .7168786, .0606169],
                    [.0139322, .0971045, .7141733]])
WHITE = RGB_XYZ.sum(axis=1)
DELTA = 6 / 29


def rgb_to_lab(rgb):
    srgb = np.asarray(rgb, dtype=float) / 255
    linear = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055)**2.4)
    xyz = (linear @ RGB_XYZ.T) / WHITE
    f = np.where(xyz > DELTA**3, np.cbrt(xyz), xyz / (3 * DELTA**2) + 4 / 29)
    x, y, z = np.moveaxis(f, -1, 0)
    return np.stack([116*y-16, 500*(x-y), 200*(y-z)], axis=-1)


def lab_to_rgb(lab):
    L, a, b = np.moveaxis(np.asarray(lab, dtype=float), -1, 0)
    y = (L + 16) / 116
    f = np.stack([y + a/500, y, y - b/200], axis=-1)
    xyz = WHITE * np.where(f > DELTA, f**3, 3 * DELTA**2 * (f - 4/29))
    linear = xyz @ np.linalg.inv(RGB_XYZ).T
    srgb = np.where(linear <= .0031308, 12.92*linear, 1.055*np.maximum(linear, 0)**(1/2.4)-.055)
    return np.rint(255 * np.clip(srgb, 0, 1)).astype('uint8')


def de00(first, second):
    L1, a1, b1 = np.moveaxis(np.asarray(first, dtype=float), -1, 0)
    L2, a2, b2 = np.moveaxis(np.asarray(second, dtype=float), -1, 0)
    c_bar = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = .5 * (1 - np.sqrt(c_bar**7 / (c_bar**7 + 25**7)))
    ap1, ap2 = a1 * (1+g), a2 * (1+g)
    c1, c2 = np.hypot(ap1, b1), np.hypot(ap2, b2)
    h1 = np.degrees(np.arctan2(b1, ap1)) % 360
    h2 = np.degrees(np.arctan2(b2, ap2)) % 360
    neutral = (c1*c2 == 0)
    dh = h2 - h1
    dh_short = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dH = 2*np.sqrt(c1*c2)*np.sin(np.radians(np.where(neutral, 0, dh_short))/2)
    hsum = h1 + h2
    hmean = np.where(np.abs(dh) <= 180, hsum/2, (hsum + np.where(hsum < 360, 360, -360))/2)
    hmean = np.where(neutral, hsum, hmean)
    c = (c1+c2)/2
    def cosd(x):
        return np.cos(np.radians(x))
    T = 1-.17*cosd(hmean-30)+.24*cosd(2*hmean)+.32*cosd(3*hmean+6)-.20*cosd(4*hmean-63)
    lsq = ((L1+L2)/2-50)**2
    dL = (L2-L1)/(1+.015*lsq/np.sqrt(20+lsq))
    dC = (c2-c1)/(1+.045*c)
    dH = dH/(1+.015*c*T)
    rt = -2*np.sqrt(c**7/(c**7+25**7))*np.sin(np.radians(60*np.exp(-((hmean-275)/25)**2)))
    return np.sqrt(np.maximum(0, dL**2 + dC**2 + dH**2 + rt*dC*dH))
