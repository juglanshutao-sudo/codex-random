# RXTE event excerpt

`xte_test.evt.gz` is copied byte-for-byte from the public Stingray 2.2.10 wheel at `stingray/tests/data/xte_test.evt.gz`. The FITS event extension identifies XTE-SOC and the spacecraft timing convention. Both GTI extensions are named GTI. Their STOP coordinates are 442847162 and 442847166 s. The demo uses the first GTI at HDU index 2. The original file is a test extract, with 1,000 events. Treat its rates as arithmetic examples. [Stingray distribution](https://pypi.org/project/stingray/2.2.10/) · [Bundled upstream MIT license](STINGRAY-LICENSE.rst)

`make_bins.py` applies the first GTI to the excerpt and counts the remaining events in five fixed bins. It stores centers as integer milliseconds, advances MJDREF by one day and adjusts the TIMEZERO offset in seconds. This provides physically equivalent coordinates expressed in two distinct clock encodings. Both local clocks refer to the same input excerpt. Run `python examples/make_bins.py my-bins.fits` with an unused filename to reproduce the bins. The CLI itself only opens the two files for reading.

`rxte-report.json` is the actual output of the README command. Observed counts per bin are 223, 245, 226, 262 and 43. Clock metadata and output row order are preserved. The tests compare its per-bin numbers against a fresh run.
