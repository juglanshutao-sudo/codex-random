# Independent final recheck · P07 539b5b3 · /root/p15

Reused the original 1×1 BSCALE=1D+120, BZERO=1, stored=1 FITS counterexample in /tmp. A fresh CLI process returned the full 121-digit integer. Compared its parsed physical column against Python's exact integer 10**120+1; equality passed. The original V1 precision finding is closed.

A fresh public cutout command on Kepler APERTURE saved a 6×4 native FITS window (3,3)..(8,6) to a temporary directory. CFITSIO, loaded through ctypes, independently opened both the new primary array and the original extensions. All 24 pixels agreed at their mapped coordinates. Checked CRPIX=(1,1), CRVAL=(3,3), CDELT=(1,1); same pixel coordinates map to the expected parent positions. Re-ran the full project unittest suite, and the CFITSIO archive probe passed for all 70 pixels. No outstanding issue identified in these rechecked paths.
