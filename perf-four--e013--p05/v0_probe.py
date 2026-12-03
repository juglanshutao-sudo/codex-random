"""Independent caliper check on the archived 600 dpi scan; coordinates in pixels."""
from PIL import Image
import numpy as np

im = np.array(Image.open('examples/adams-600.jpg').convert('RGB'), dtype=int)
bg = np.median(im[:15].reshape(-1, 3), axis=0)
mask = np.max(abs(im - bg), axis=2) > 43
# Inspect each hand-selected, non-overlapping window on the clear left edge.
windows = [(65, 99), (112, 146), (160, 194), (208, 242), (256, 290),
           (304, 338), (352, 386), (400, 434), (448, 482), (496, 530), (544, 578)]
centres = []
for lo, hi in windows:
    edge = np.argmax(mask[lo:hi, :100], axis=1)
    near = np.where(edge >= np.max(edge)-1)[0]
    centres.append(round(lo + float(np.mean(near)), 2))
print('left_notch_centres_y_px', centres)
span = centres[-1] - centres[0]
print('intervals', len(centres)-1, 'span_px',span, 'gauge',round(20*600/25.4*(len(centres)-1)/span,3))
