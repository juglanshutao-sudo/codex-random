"""Rebuild the demo observation bins from the public Stingray RXTE test extract."""
from pathlib import Path
import sys
from astropy.io import fits
import numpy as np

HERE = Path(__file__).resolve().parent
with fits.open(HERE / "xte_test.evt.gz") as src:
    times = src[1].data["TIME"]
    start, stop = src[2].data[0]
    accepted = times[(times >= start) & (times < stop)]
    # Five 300-second observation bins. Edges are in the original spacecraft clock.
    edges = 442845900 + np.arange(6) * 300
    counts, _ = np.histogram(accepted, edges)
hdu = fits.BinTableHDU.from_columns([
    fits.Column(name="TIME", format="J", unit="ms", array=(np.arange(5)*300 + 150)*1000),
    fits.Column(name="COUNTS", format="J", unit="count", array=counts)], name="RATE")
# Shift the bins' reference epoch ahead by a day; express the bin centers in ms.
hdu.header.update(TIMEUNIT="s", MJDREFI=49354, MJDREFF=0.000696574074,
                  TIMEZERI=442759503, TIMEZERF=.37842941, TIMEDEL=300, TIMEPIXR=.5,
                  TIMESYS="TT", TIMEREF="LOCAL", CLOCKAPP=True)
fits.HDUList([fits.PrimaryHDU(), hdu]).writeto(sys.argv[1], overwrite=False)
print(f"Screened {len(accepted)} of {len(times)} source events into counts {counts.tolist()}.")
