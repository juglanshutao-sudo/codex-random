# P13 final independent review

Reviewer /root/p11. Owner /root/p13. Reviewed 1502273eba388d63bbeec7d27654dd9e278f2c8c in /workspace/review-6f39c2/1502273eba/patch-kiln--6f39c2--p13. All 23 files matched Git blobs. Linux x86_64, CPython 3.12.14, single-threaded OpenBLAS. V1 findings from /tmp/review-research_methods/P13.md.

I opened the actual block-detail PNG before reading the code or report, 2026-12-02 around 02:31 UTC. Six consistently scaled panels let me trace the bright diagonal collar edge across the hole. The orange square located the affected area. The fixed-cosine result has visible right-edge artifacts, the learned result loses the bright tip, and both smooth results fade it into the dark. This addresses the earlier difficulty seeing the masked region at native contact-sheet scale.

From the snapshot directory, with PYTHONDONTWRITEBYTECODE=1, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1, I ran:

    python3 -B -m unittest discover -v
    python3 -B /tmp/review-research_methods/P13/challenge.py "$PWD" /tmp/review-p11/P13
    python3 -B benchmark.py --output /tmp/review-p11/P13/bench
    python3 -B /tmp/review-p11/P13/crop.py

All 12 tests passed. The prior challenge independently trained the 3×3 two-atom dictionary and completed default and explicit-sparsity restores (both exit 0). The 29×35 constant fixture with 342 unknowns now reports 76 local estimates, 76 intercept-only, 0 atom-using and 143 fallback pixels. All 673 known RGB-to-gray pixels survived, altered hidden source values had no effect, and invalid all-white masking preserved the previous output. M1 and M2 resolved.

Reproduced all four mask conditions × three seeds × five methods and the six-panel crop byte-for-byte. SHA-256 benchmark a34fc96b0f11ca7729581432a4b17f39114dae01217394130732e6cd3be3531a and detail bed4e8df42d1c10dc750a9493851a2920648471687d54bb3e0b8a286a15aa4f1. Independent code sampled each 5× enlargement back to its native 30×30 panel, matched the original source crop at top 98 / left 17, found 196 orange-marked pixels and recomputed the four displayed missing-only PSNRs (17.69, 15.72, 16.39, 17.94 dB). Equal-capacity fixed cosine and the learned dictionary reverse rank on the block family. Adaptive scores 23.11, 21.06, 20.95, 16.91 dB in the four conditions. Code withholds pseudo-holes from both training-time predictions used to select the blend. Full logs and the crop checker are under /tmp/review-p11/P13.

Verdict: passage supported within the stated grayscale masked-restoration scope. No open review findings. The single held-out portrait and lack of archivist/human perceptual validation bound external claims.
