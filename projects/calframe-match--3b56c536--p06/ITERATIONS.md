# Iteration record

## V0 — Can a header-only test distinguish uncertainty from rejection?

**Goal.** Evaluate a common failure case before building the inventory. A blue science exposure has the same duration as a warm master dark and the same canonical filter as a flat with missing Y binning.

**Change.** Generated conventional primary-image FITS files with padded image arrays. Read the actual primary cards for the blue light and two problematic masters. Implemented a small probe comparing exposure-only selection, missing-as-wildcard binning and explicit evidence.

**Test and outcome.** Running `python -B tools/probe.py` yielded a dark-temperature difference of 6.0 °C against the 1 °C limit. The wildcard accepted the flat; the strict result was unknown. [Raw output](evidence/v0.json)

**Remaining.** The probe inspected a single candidate of each type. It had no session-level decisions, user policy, tie ranking or grouped acquisition needs.

## V1 — Can the operator audit, repair and rerun a whole session?

**Change.** Added a profile validator, alias and unit evidence, per-type comparisons, rational ranking with ties, recursive FITS discovery, grouped nominal acquisitions, flagged input errors and an offline CLI with text and JSON. Generated two same-setting blue lights on one night and one red light on another plus the prebuilt masters.

**Test and outcome.** The baseline covered 1/3 lights, with two acquisition targets for both affected lights. Substituting the two repaired master files gave 3/3 covered, and adding a second compatible dark retained both best paths. The executable contract compared regenerated fixture bytes and all input hashes after the three audits. CFITSIO independently decoded all 11 primary arrays. [Acceptance run](evidence/v1-tests.txt) · [CFITSIO readings](evidence/fits-reader.json)

**Remaining.** An equal-size cropped light and dark can have different detector origins. The standard profile also cannot encode a camera-specific readout mode. These are concrete limitations of a fixed set of header fields. Independent assessment is pending.
