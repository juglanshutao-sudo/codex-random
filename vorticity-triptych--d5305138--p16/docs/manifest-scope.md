# Artifact and source binding scope

`evidence/artifact-manifest.json` is the unchanged **historical V1 delivery snapshot**. It includes the then-current source and bookkeeping. It is not a promise that the README, project/version metadata, owner/iteration records or reviewed implementation remain identical after later work. The original media, recipe, numerical states and reviewer inputs are separately frozen by `evidence/v2/historical-bytes.json`; the final owner check verified all 64 of those bytes again.

## V3 producer identity

The completed renderer fingerprint is `eb0f37590cb91f559b950143a2b7216f4f182ebecb7fadceb76efec259c8a91a`. It binds nine named producer files, exact study/score and encoder configuration. Those nine files were not changed after the primary run began and still match `outputs/v3/comparison-report.json`. The package version marker is outside that numerical producer set; changing it to 3.0.0 does not claim a newly rendered film. All actual executable files, including the version marker and transport/recovery tools, are nevertheless covered by the final payload manifest.

The raw producer report's `owner_selection` and the driver completion's inspection-pending status are chronological observations. They remain unedited; the actual later selection is in `evidence/v3/owner-inspection.json`. Independent reviewer status is not written into the scientific producer fingerprint.

## Stable release payload

`tools/release_manifest.py build` creates `evidence/v3/release-payload.json`. `python3 tools/release_manifest.py verify` recomputes its exact named scope and refuses missing, extra-in-scope or changed files. The manifest records file size/SHA-256 and a canonical digest of the ordered entry list. It includes executable source/tests/tools/examples, requirements, original and V3 scores, frozen protocol/method records, original V1 historical payload, new complete media and numerical/recovery evidence.

It excludes README, `project.json`, all owner reports, iterations, handoff/status documents and **all `docs/reviews/` content**. It also excludes its own file, its verification output, mutable driver status/lock, scratch/Python caches, raw V3 pair NPZ caches and duplicate V3 segment MP4s. Completed immutable method/results records are named explicitly in the tool; publication and review bookkeeping cannot silently enter the payload by filename proximity. The manifest is an artifact-integrity boundary, not independent scientific approval or a cryptographic authorship signature.

The six V3 original NPZ byte streams are represented by **18 lossless parts and six `.parts.json` manifests**. Those parts, their whole-file/part hashes and the restoring/verification tools are included. Raw `outputs/v3/checkpoints/pair-*.npz` are ignored reconstructable caches and are not counted as files saved in Git. Running `python3 tools/checkpoint_parts.py restore` restores exact original ZIP bytes without numerical transformation. Original V1 checkpoints remain normal tracked NPZ files.

Re-running a verifier may legitimately regenerate evidence or preview bytes. Before treating altered evidence as a new edition, inspect the difference and rebuild the payload manifest; do not silently amend an old signed-off scope. The tracked-only copy test is a snapshot of actual index blobs at its recorded time, not a circular claim that its own later report was in that earlier snapshot.

The root publisher's final **Git tree** binds every committed byte, including mutable documentation and independent-review records, at a specific version. The project owner does not invent or self-sign that tree or a remote commit. Independent review can add its own evidence without changing the numerical producer or immutable release payload.
