# P02 methods and implementation review

Project ID `20261201-3b56c536-P02`. Reviewer `/root/research_methods`. Immutable commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. First review, 2026-12-01. CPython 3.12.14, Linux 6.18.64 x86_64. Matplotlib 3.10.8 for figure inspection.

**CHANGES REQUESTED for numerical output.** The prespecified comparison and segmentation implementation pass. There is one low-severity CLI defect.

**Low · a positive optimal loss can be reported as zero.** A valid, single-sample fit with sample `1e-200`, grid `[0]`, penalty 1, cap 1 and minimum length 1 prints objective `0.0` for both models. Its true optimal loss is the positive square of the parsed sample. The README says the magnitude must be representable for JSON export, and the code already rejects overflows. Check that a positive exact integer objective did not round down to zero, then return a diagnostic or export an exact representation. This affects extremal input magnitudes and can falsely report a perfect fit. The published main runs stay well within range. The full input and printed outputs are in independent.md and independent.log.

I enumerated every sequence of finite-grid fitted levels on 70 additional short signals with quarter- and half-unit observations and varied minimum lengths, penalties and caps. Objective and minimum cut count matched both CLI fits on every case, including zero penalties. A record shorter than minimum duration exited 2. The two study methods use identical levels, duration constraints, penalties and noise. For each noise seed, matching the two label interpretations yielded identical cuts, levels, objective, and physical event detection across all 384 comparisons. This appropriately separates observational identification from scoring.

The 816 CSV rows use 24 noise draws. Each isolated-artifact method evaluates 48 cases on the same 24 underlying noises. Squared loss had 92 extra cuts and 48 persistent-step hits. Capped loss had 0 extra cuts and 48 hits. The released graphic shows both prescribed pulse amplitudes, losses and occupancies at 1, 2, 4 and 8 samples. The first tested majority for capped loss is 4. This does not locate the first threshold at untested durations.

**Calibration boundary.** The generator explicitly rounds observations to nine decimal places. With levels and signal multiplied by 1e-10, squared parameters multiplied by 1e-20, and no noise, the entire true post-step plateau becomes zero. Both methods then have zero true-step recall. This is a documented additional measurement operation. Performance has no unit-rescaling invariance under that operation. The Fearnhead–Rigaill, ruptures and changepoint references motivate the comparison. None is a numerical benchmark implementation in this study.

## Commands and raw evidence

I used an isolated git archive and read the assigned frozen brief, README, model/CLI code and protocol. No project source was changed. The study output directories are outside the archive's project directories.

```sh
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-methods-UpeFfc
cd /tmp/research-methods-UpeFfc/projects/burst-or-step--3b56c536--p02
python3 -B burst.py fit results/sample.json > /workspace/scratch/reviews/P02/research_methods/command1.log 2>&1
python3 -B burst.py study /tmp/research-methods-UpeFfc/p02-run > /workspace/scratch/reviews/P02/research_methods/command2.log 2>&1
python3 -B verify.py > /workspace/scratch/reviews/P02/research_methods/command3.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P02/research_methods/independent.md | bash > /workspace/scratch/reviews/P02/research_methods/independent.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P02/research_methods/alternate.md | env MPLCONFIGDIR=/tmp/research-methods-UpeFfc/mpl XDG_CACHE_HOME=/tmp/research-methods-UpeFfc/cache bash > /workspace/scratch/reviews/P02/research_methods/alternate.log 2>&1
```

All top-level commands exited 0, including the independent drivers that asserted intentional invalid-input exit codes. Each redirected file preserves raw stdout and stderr. The independent Markdown files contain executable command bodies and inputs. The author verifier was used as a reproduction check alongside the independent experiments.
