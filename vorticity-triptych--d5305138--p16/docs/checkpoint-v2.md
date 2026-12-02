# V2 checkpoint integrity repair — owner, pending independent recheck

Finding: P16-CR-001. The original immutable V1 media/checkpoints and reviewer material remain in their original paths. New author evidence is confined to `evidence/v2/`. The reviewer alone decides finding closure.

## Frozen repair contract (before changing production loading)

The exact reviewer trigger must fail before returning Fluid or writing resume output: change only V1 frame-864 metadata.gap from 0.52 to zero. New state identity must bind the actual geometry; a nonzero closed-face velocity cannot be saved as verified state. Legitimate V1 checkpoints must still load without modifying their bytes. New saves use an explicit versioned envelope and must roundtrip exactly. Checkpoints immediately on either side of opening events use end-of-step semantics: frame N has completed steps 0..N-1, so the active event index is N-1. Frame zero is the declared zero-gap initial state; frame-zero events apply at the first step.

The actual red run is `python3 -m unittest discover -s tests -p test_checkpoint_integrity.py -v`, retained in `evidence/v2/checkpoint-red.txt`: the corrupt gap was accepted, geometry identity did not change, boundary-inconsistent save succeeded, and new format assertions failed. Existing event-side roundtrip semantics passed. No artificial failure was injected into the implementation.

## Format and compatibility design

`tidal-checkpoint-2` binds format, numerical version, geometry reconstruction version, full configuration and score, frame, gap and a digest of fluid/open-face/dye masks, followed by all dtype/shape/array bytes. Loading also checks gap against the score/frame, reconstructs geometry, and validates finite arrays, canonical dtypes, zero closed-face velocity, zero solid-cell pressure/dye and scalar bounds. Save checks these invariants before creating a file. Hash identity is an accidental-corruption check, not a digital signature against an attacker who can rewrite everything.

Legacy V1 has no format field and retains numerical version `mac-rk2-bounded-maccormack-1`. It is accepted only with its original exact config keys, original legacy checksum, and freshly validated scheduled gap and boundary invariants. Its arrays are not altered to hide corruption. The returned object uses the new identity; the original legacy identity is exposed in migration metadata and CLI output. Saving creates format 2 in the requested destination. Old source files are not automatically rewritten. Numerical version and checkpoint envelope version are distinct: integrity changes alone do not change the V1 velocity/dye integration.

Current owner status will be updated with green evidence; independent finding remains open until the original reviewer rechecks a fixed source.
