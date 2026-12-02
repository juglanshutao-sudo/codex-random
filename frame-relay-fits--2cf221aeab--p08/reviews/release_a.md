# Frame Relay independent release review

Reviewer /root/release_a. Batch 20261201-2cf221aeab. Reviewed commit 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 via per-file git show. Verdict **changes requested**.

Read the FITS proposal, scope and references to Astropy Cutout2D, ccdproc trim_image, CFITSIO, all implementation and regression examples. The FITS crop and affine transfer have a clear operational use. Ran ./verify.sh successfully (six BITPIX encodings and both scaling forms in the suite). The documented inventory located a 6 × 4 detector extension and an empty primary. The documented reverse cut (5:2,4:2) produced exactly the delivered reverse.fits and receipt. Independently unpacked its big-endian samples as 45,44,43,42,35,34,33,32,25,24,23,22. CFITSIO itself reopened the output and reported 4 × 3. Pixel digest 699beda8a59e53597a7e36ff4f0273d7231db4c9f5336f489c0fe70940d01d5a.

## Finding A1 · Valid scientific-notation calibration fails output

Starting from sample.sample(extra={'CDELT1':'1E-80'}), write the fixture bytes to in.fits, then run python3 relay.py cut in.fits 2:4,2:4 out.fits --hdu 1. The result is exit 1, no output, “Cannot encode CD1_1 exactly.” The same test with CRVAL1=1E+80 fails on CRVAL1. CFITSIO's independent ffgkyd read returned respectively 1e-80 and 1e+80 with status zero. Both values fit exactly in a legal exponential FITS card. Forcing a fixed decimal representation unnecessarily rejects otherwise supported nonsingular LINEAR input.

Select a compact, exact exponential notation when a fixed notation exceeds the FITS card. Acceptance requires the two explicit FITS cases to survive crop and reopen with the exact expected mapped calibration and unchanged pixel bytes. Retain an explicit rejection for values which truly cannot fit.
