# V2 checkpoint integrity repair — owner, pending independent recheck

Finding: P16-CR-001. The original immutable V1 media/checkpoints and reviewer material remain in their original paths. New author evidence is confined to `evidence/v2/`. The reviewer alone decides finding closure.

## Frozen repair contract (before changing production loading)

The exact reviewer trigger must fail before returning Fluid or writing resume output: change only V1 frame-864 metadata.gap from 0.52 to zero. New state identity must bind the actual geometry; a nonzero closed-face velocity cannot be saved as verified state. Legitimate V1 checkpoints must still load without modifying their bytes. New saves use an explicit versioned envelope and must roundtrip exactly. Checkpoints immediately on either side of opening events use end-of-step semantics: frame N has completed steps 0..N-1, so the active event index is N-1. Frame zero is the declared zero-gap initial state; frame-zero events apply at the first step.

The actual red run is `python3 -m unittest discover -s tests -p test_checkpoint_integrity.py -v`, retained in `evidence/v2/checkpoint-red.txt`: the corrupt gap was accepted, geometry identity did not change, boundary-inconsistent save succeeded, and new format assertions failed. Existing event-side roundtrip semantics passed. No artificial failure was injected into the implementation.

## Format and compatibility design

`tidal-checkpoint-2` binds format, numerical version, geometry reconstruction version, full configuration and score, frame, gap and a digest of fluid/open-face/dye masks, followed by all dtype/shape/array bytes. Loading also checks gap against the score/frame, reconstructs geometry, and validates finite arrays, canonical dtypes, zero closed-face velocity, zero solid-cell pressure/dye and scalar bounds. Save checks these invariants before creating a file. Hash identity is an accidental-corruption check, not a digital signature against an attacker who can rewrite everything.

Legacy V1 has no format field and retains numerical version `mac-rk2-bounded-maccormack-1`. It is accepted only with its original exact config keys, original legacy checksum, and freshly validated scheduled gap and boundary invariants. Its arrays are not altered to hide corruption. The returned object uses the new identity; the original legacy identity is exposed in migration metadata and CLI output. Saving creates format 2 in the requested destination. Old source files are not automatically rewritten. Numerical version and checkpoint envelope version are distinct: integrity changes alone do not change the V1 velocity/dye integration.

Current owner status will be updated with green evidence; independent finding remains open until the original reviewer rechecks a fixed source.

## Actual owner green evidence

- `evidence/v2/checkpoint-green.txt`: 12 tests passed after the real red run, including all six original V1 checkpoints, event-side states 576/577, 588/589 and 660/661, mask identity, closed-face rejection and exact new-format roundtrip.
- `evidence/v2/probe-01/result.json`: the exact frame-864 damaged-gap input is rejected by actual `resume --frames 0`, exit 2, without changing an existing output sentinel. The synthetic input/output bytes were indexed in that JSON and then removed; the original V1 checkpoint was not modified.
- A real full-resolution replay from V1 frame 576 continued 288 steps to 864 in 209.948 seconds. u/v/p/dye all equal the original frame-864 arrays byte-for-byte. Legacy identity remains `4ca8c53f2f3a8d30b15a92638201cc7aafafe95e8b643f4977219e2deb882723`. The migrated envelope and its exact reload are preserved in the new V2 evidence directory. All 64 pre-existing historical payload/reviewer files in the author's scope check still matched.

V3 adds `mac-rk2-transport-2` as the numerical family version and explicit dye precision/scheme/velocity-reconstruction/CFL configuration. The loader still accepts strict legacy V1 and the already-created V2 format-2/old-numerical envelope, checks their original checksums, and exposes both old/new numerical versions in `checkpoint_origin` and CLI migration output. `evidence/v3/v2-format-compatibility.json` records an actual load of the V2 migrated file. New writes use format 2 and the current numerical version. These defaults preserve V1's float32/bilinear bounded-MacCormack evolution; the controlled V3 pair explicitly selects float64/RT0 for both methods.

P16-CR-001 remains **corrected by owner / pending independent recheck**. No reviewer file or finding status has been altered by the author.
