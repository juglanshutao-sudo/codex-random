# P02 · pre-development feasibility check

## Actual provenance

The upstream addition explicitly identifies the Jacksboro DEM as derived from SRTM. The installed archive is Matplotlib 3.10.8, SHA-256 d493f50a33e82a4420494c54d1fca1539d177bdc27ab190bc5fe6e92f62fb637. Its latitude and longitude increments are 3 arcseconds. A specific data release and processing history are absent from the archive. [Upstream addition](https://github.com/matplotlib/matplotlib/commit/ed5cd76d231a82) · [USGS SRTM overview](https://www.usgs.gov/centers/eros/science/usgs-eros-archive-digital-elevation-shuttle-radar-topography-mission-srtm)

The Matplotlib licence grants use and distribution of the package under its notice conditions, and the official example reads this file locally. The file contains no separate license and the sample-data README gives no individual attribution terms. Use the user's installed sample through an optional loader. Publish the checksum and performance numbers. The synthetic suite is self-contained. [Matplotlib licence](https://matplotlib.org/stable/project/license.html) · [Official example](https://matplotlib.org/stable/gallery/specialty_plots/topographic_hillshading.html)

## Hand calculation and one-tile check

In a one-row left-neighbor example, samples 0,1,2,3,4,5,6,32767 produce unsigned zigzags 0,2,2,2,2,2,2,65522. At width 2, their eight low pairs become a8 aa (least-significant pair first); the only exceptional index is 7, upper value 16380 (3ffc). With one-byte mode, one-byte width, little-endian exception count 1 plus one pair of uint16 integers, the payload is ten bytes, compared with 20 bytes for the no-exception width of 16 or 17 for a raw tagged tile. The confirmed bytes are 01 02 01 00 a8 aa 07 00 fc 3f. Archive-level index is deliberately omitted in this local cost probe.

Under this patch format a full 32×32 tile costs 4 + 128b + 4e bytes. Increasing b by one costs 128 bytes; saving exactly 32 patches ties, saving at least 33 improves the size. On a constant-width choice, predictor can spread one input impulse to more than one residual. Our Jacksboro 32×32 upper-left tile went from 908 bytes to 984 with 10 changed pixels. At 263 changed pixels (25% target) the best horizontal encoding cost 2052 bytes, so the 2049-byte tagged-raw escape wins. This single block explores feasibility only. Rerun with python check.py. See observed.txt for all densities.
