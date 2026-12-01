# Version evidence

| Stage | Goal and change | Verification | Residual |
| --- | --- | --- | --- |
| V0 | Test the singularity using exact rational arithmetic through a two-edge pupil. | [Probe](evidence/v0_probe.py), [raw run](evidence/v0.txt) and [hashes](evidence/V0.sha256). The 50 mm, f/8, 0.025 mm case crosses at exactly 12,550 mm. | Single setup, no graphic or print workflow. |
| V1 | Convert intended print/view geometry into acceptable image blur. Solve each available aperture, choose the widest covering stop, produce PDF card and machine-readable result. | [Tests](evidence/v1-tests.txt) include independently propagated rays at 35 lens/focus combinations, unit-equivalent settings, and H with its adjacent representable floats. [Vector checks](evidence/v1-print.txt) recover 210 × 148 mm and 49.99999 mm between ruler endpoints. [Raster](evidence/valley.png) inspected at 1200 px. Initial raster showed poor substitution of standard fonts. Embedded Vera removed this spacing problem. [Artifact digests](evidence/V1.sha256). | Physical paper/printer and real lens untested. No automatic refocus suggestion for an infeasible subject at the specified focus. |

Reproduce the example by running the README command. For a PDF check install PyMuPDF and run `python evidence/check_print.py` after generating `evidence/valley.pdf`. The PNG used for inspection was rendered by `pdftoppm -scale-to 1200 -png -singlefile evidence/valley.pdf evidence/valley`. For the same environment and settings, ReportLab's invariant metadata makes PDF generation deterministic.
