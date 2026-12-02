# V2 correction protocol — frozen before fixes

Read independent `creative-v1.md/.json` and its recovery-probes-01 inputs on 2026-12-02. Findings remain open until the original reviewer independently checks the corrected source. Original reviews and V1 media are immutable for this work.

## P14-CR-001: validate before computing

Cause: CLI JSON accepts NaN, and production audit validates only time / some coordinates. NaN in residual or rotation reaches max/min reductions, where it can disappear without failing a check.

Correction: reject nonstandard JSON constants at ingestion; independently validate every required pose field and every numeric leaf (finite real values, exact vector lengths, nonnegative residuals, integer frame/iteration, strict booleans), including metadata used for certification. Validate source score and thresholds. Derived overflow must also fail. Invalid structures return failed checks and no valid-looking metrics; no partial geometry is certified. Compare reported angles, rotation, distance, contact summary and length reach with actual/source data as well as residuals.

Red/green: use the exact two reviewer pose inputs copied into owner fixtures; run actual CLI before/after. Add numeric-leaf mutation tests for NaN, infinities, strings, booleans and null, and malformed structures. Preserve raw phase logs separately.

## P14-CR-002: verify ownership and protect mixed directories

Cause: overwrite accepts any directory with a file named manifest.json, then replaces and deletes its entire contents.

Correction: require a complete recognized Pinjoint export: schema, settings, required generated file inventory, source recipe hash, each file's bytes/hash, valid source recipe and pose structure, safe relative generated filenames, no symlinks, and exact inventory including directories. A generic/empty marker, modified file or foreign addition rejects overwrite before any rendering. Recheck the same inventory immediately before publication to catch additions while rendering. Preserve old directory until successful atomic rename and restore on publish failure. A mixed directory is rejected rather than silently deleting foreign files.

Fixtures are isolated synthetic directories. Test generic manifest, empty marker, genuine-plus-foreign, altered known file, traversal, symlink and valid genuine export replacement. No test touches real unrelated data. Export manifests hash only generated deliverable files, never reviewer reports, version bookkeeping or themselves.

## Preservation

Before mutation record SHA-256 of all original outputs/wave, bow and step files into evidence/v2/v1-artifacts-before.json. After V2/V3 compare the same paths byte-for-byte. New outputs belong under outputs/v2 or outputs/v3. Historical V1 author logs remain unchanged.
