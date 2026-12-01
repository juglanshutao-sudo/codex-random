# Calframe Match independent review

Project ID 20261201-3b56c536-P06. Reviewer /root/review_tools. Reviewed commit c401be8469c6d1bda576b4f506f06c854ce4ec1b from a Git archive. Linux x86_64 6.18.64, CPython 3.12.14, 2026-12-01.

**Verdict: changes required. Open medium severity finding.**

One corrupt primary header aborts an entire mixed session. Replacing bytes 8–9 of the first SIMPLE card with two spaces leaves its keyword at the expected position but makes it a non-value card. Direct dictionary indexing in fits_primary.read_primary then raises KeyError. With two otherwise covered lights the command exits 1, writes no JSON and prints a traceback. The documented exit 1 should carry a complete audit of the other lights and an input_problems row for the corrupt file. Read the card defensively and raise the per-file validation exception.

Independently exercising the CLI with two copies of a valid light gave two covered frames. Changing their detector label from CCD-A/West to CCD-Z/West produced exactly three shopping-list rows, one per master kind, each covering both lights. The supplied gap sample distinguishes temperature mismatch from absent binning. Source inspection confirms flat/filter and dark/tolerance predicates and per-pair metadata diagnostics. Observations cover conventional FITS headers and the fixture profile; pixel-level calibration and undocumented changes of optical train remain unmeasured.

Siril connects exposure and temperature to dark selection, Astropy works directly with scan-time metadata, and ASTAP's July 2023 release history records an incompatibility-reason column. These demonstrate the operational need and existing alternatives. The portable structured report and deduplicated acquisition list are the specific distinction. [Astropy](https://www.astropy.org/ccd-reduction-and-photometry-guide/v/2.0.1/notebooks/03-05-Calibrate-dark-images.html) · [Siril](https://siril.readthedocs.io/en/stable/preprocessing/calibration.html) · [ASTAP history](https://www.hnsky.org/history_astap.htm)

## Reproduction

From a freshly extracted archive, the project-relative commands below run the sample, the project's own checks and independent review cases. The Python probe prints its subprocess invocations and results. Independent results, maintainer test log and sample stdout are in this directory.

```sh
git -C /workspace/20261201-3b56c536 archive c401be8469c6d1bda576b4f506f06c854ce4ec1b projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-C401
cd /tmp/review-tools-C401/projects/*--p06
python -B tests/verify.py
python -B calframe.py --lights sample/lights --masters sample/masters/common --masters sample/masters/gaps --profile sample/profile.json
python -B /workspace/scratch/reviews/P06/review_tools/probe.py
```
