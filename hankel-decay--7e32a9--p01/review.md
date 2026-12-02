# Independent review and iteration

V0 and V1 were frozen together at commit `fbf8bf0`. The sequence of setting the targets before executing the V0 and V1 experiments is the author’s execution record. The frozen Git revision binds the reviewed code, protocol and evidence.

| Independent reviewer | Scope at `fbf8bf0` |
| --- | --- |
| `/root/review_p01_prior` | Problem and prior work. Flagged fixed-norm Gaussian directions and requested the primary paper, explicit scope and clearer protocol timing. |
| `/root/review_p01_method` | Method and implementation. Independently reproduced the benchmark and identified the mixed damping denominators. |
| `/root/review_p01_repro` | Reproduction. Independently reproduced the benchmark and identified the tolerance-label and pooled damping reporting issues. |

V2 made the tolerance criterion explicit, added frequency-conditioned damping with trial and estimate counts, clarified cross-cell seed reuse and fixed-norm noise, and linked the primary paper. Phase interference and mislocated poles can inflate the earlier pooled damping error, which is why V2 reports the two subsets separately.

V3 adds bounded variable projection at fixed pencil frequencies to investigate the large damping errors found in V1. The new [protocol](protocol.md) was written before executing the V3 sweep according to the author’s execution record. It shares a Git revision with the implementation and evidence. The same 768 signals are used for paired comparison. This preserves the original benchmark and makes V3 a follow-up on the observed dataset. Out-of-family tests remain future work. See the updated [summary](evidence/summary.json) for the results and the [README](README.md) for the clipping sensitivity check.

Reviewer `/root/review_p01_method` independently verified snapshot `f005aa4`. Six tests passed and the three outputs from 768 trials were byte-identical. Damping MAE fell 61.27% across all two-pole fits and 19.25% in the frequency-tolerance subset. For a fresh run with 32 seeds from 672101 through 672132 on the same grid, the respective drops were 50.45% (748 trials) and 13.64% (649 trials). One fallback was included. V2 issues closed. The positive result is scoped to the tested signal model and parameter grid.

## Safe reproduction and clipping comparison

The independent audit tested the original saved revision `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2`. An occupied output directory entry could overwrite earlier files or leave partial new results. The revised runner preserves occupied entries, writes all files to staging before publishing any, and uses exclusive installation with rollback on ordinary errors. The original evidence files stay unchanged. Tests cover occupied files, directories and dangling symlinks, a failed late install, and a simultaneous publication race.

The audit also compared waveform refitting with simple clipping on fresh seeds. The CLI now exposes that seed range without monkeypatching and can generate a paired comparison separately from the original report. This comparison is a follow-up on the same experimental grid. See the commands and scope in the [README](README.md).
