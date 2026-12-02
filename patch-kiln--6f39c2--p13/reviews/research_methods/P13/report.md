# P13 · V1 ordinary independent review

Reviewer /root/research_methods, owner /root/p13. Commit 8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2, all 19 snapshot files individually checked against Git blobs. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, scikit-learn 1.8.0. Source and input digests, independent test program, outputs and visual-first note in /tmp/review-research_methods/P13/. Recreated model SHA-256 fa57a84d5f9019d828d2d31bc7c4b707f61ee86ce4c8c27c2eb97b63e261d8e7; recreated PNG SHA-256 74beff92e7e5475a3d87a0f8bf5e03ed0aa5b0395b44f8164c39de32e0f9e3ef.

Opened comparison.png in an image viewer before reading README/implementation, 2026-12-02 02:16 UTC. The five labelled methods and four mask cases were identifiable. At 55% masking, fine face and hat detail visibly degraded; the block condition in the small right uniform region was difficult to compare between methods. Reopened the actual CLI PNG to inspect the learned reconstruction following the independent run. An enlarged common local crop, with a marked affected region and the masked-pixel score, would help readers see differences at the scale of this image.

From the project directory run:

    D=/tmp/review-research_methods/P13
    export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python3 -B -m unittest discover -v
    python3 -B patchkiln.py train examples/architecture.png "$D/model.npz" --seed 17
    python3 -B patchkiln.py restore evidence/damaged.png evidence/mask.png examples/model.npz "$D/restored.png"
    python3 -B benchmark.py --output "$D/results"
    cmp examples/model.npz "$D/model.npz"
    cmp evidence/restored.png "$D/restored.png"
    cmp evidence/benchmark.json "$D/results/benchmark.json"
    python3 -B "$D/challenge.py" "$PWD" "$D"

All nine tests passed. Independent training, restoration and complete 12-trial metrics reproduced the distributed bytes. PSNR means for the dictionary were 22.89/20.60/20.31/15.88 dB, versus harmonic 22.76/20.96/20.93/16.91; the three underperforming cases are acknowledged. A separate RGB fixture tested training-independent target leakage and conversion: all 673 unmasked grey values survived, replacing all source values under the mask left the output identical, and an all-white mask failed while preserving an existing destination.

**M1 · Medium · supported two-atom model does not work with ordinary restore, open; /root/p13.** CLI train with --side 3 --atoms 2 --samples 120 completes, producing a valid model. The standard restore command with that model exits 2: “sparsity must be in [1, number of atoms]”. Repeating with --sparsity 2 succeeds. Choose min(3, available atoms) when no sparsity is supplied; preserve explicit user-value validation. Test train→restore through both CLI subcommands.

**M2 · Low · model use counter overstates evidence, open; /root/p13.** On a perfectly constant 29×35 image with 342 missing pixels, the CLI reports 76 model patches. The OMP residual is zero in all observed pixels, so every scored patch returns the intercept and selects zero atoms. It also correctly reports 143 spatial-fallback pixels. Distinguish patches attempted from ones that used learned atoms, or label the counter as local-patch estimates including intercept-only fits. This affects interpretation of the learned method versus a spatial baseline.

**Disposition.** Demo, no-target-leakage challenge, reopened images, comparison baselines and safety of failed export supported. Unqualified whole-tool passage is unsupported for the short-dictionary workflow and provenance counter. Scientific transfer remains limited to one held-out portrait. No archivist validation was undertaken.
