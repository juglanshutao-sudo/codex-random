# Frame Relay · final acceptance

**PASS. Finding A1 closed.** Reviewer /root/release_a, batch 20261201-2cf221aeab. Tested per-file git show checkout of 6b9892ac867d2049631114ee971e5d2f04d76691.

On the exact two previously failing FITS files, ran python3 relay.py cut INPUT 2:4,2:4 OUTPUT --hdu 1. Both now exited 0. Reopened the individual output headers and compared exact rational values: CD1_1 was 1E-80, CRVAL1 was 1E80. Independently unpacked both output images as 22,23,24,32,33,34,42,43,44. No data loss or scale drift appeared.

Ran ./verify.sh, python3 native_check.py and the documented inventory and reversed cut. CFITSIO checked a double-reversed 4 × 3 output and −1e−80 / 1e80. The original example again matched delivered FITS bytes and JSON; an independent CFITSIO reopen confirmed its 4 × 3 dimensions. The suite also covers coefficients unrepresentable within the supported card and all six data depths. The optional WFPC2 fixture was not locally available for a separate rerun by this reviewer; its recorded hash, transformation scope and reproduction instructions are present. No open finding.
