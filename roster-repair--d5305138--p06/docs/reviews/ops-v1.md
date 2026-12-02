# P06 independent operations review — V1

- Reviewer: `/root/review_ops`; no implementation participation.
- Reviewed commit: `232a981f5040e809bd32fcb35ebc4169e627021e`
- Project tree: `70e373891dcf927748e1e7879565064354ed9d51`
- Canonical source SHA-256: `53522be66f26f74da585181105319f28c65bb0630b30ec0a904b411882d53c61` (32 bound files checked against workspace bytes).
- Verdict: **pass**. No Important/Critical issue found within the declared local-horizon model.

## Actual independent checks

Read the complete search, input parser, independent schedule checker, CLI, tests, README, references and P06 brief. The lower bound `(current_changes, current_squares + remaining_seats)` is admissible: changes never decrease, and every added assignment adds at least one to total squared workload. A prune against the lexicographic incumbent therefore preserves the promised objective priority. Budget exhaustion returns `unknown`, including when a feasible incumbent exists.

The reviewer wrote a Cartesian enumeration oracle that imports neither production `prepare` nor `audit`. It separately parses timestamps, checks every pair of a worker's intervals, start-date uniqueness, explicit consecutive-date sets, qualifications, availability and locked identities, then calculates changed-seat count and squared workloads. **160 fixed-seed cases and 75,494 assignments** were enumerated: **92 optimal and 68 infeasible cases**, all matching the implementation. Inputs cover 2–4 workers, 3–6 seats, two skills, missing availability, partial baselines, locked seats, overnight and long shifts, coincident dates, rest values 0/60/480/720 minutes and consecutive limits 1/2/4.

A separate priority witness keeps all four existing A assignments at objective **[0,16]**, although a feasible redistributed roster has squared workload **6**. Zero nodes and zero seconds return `unknown`. The six declared tests also passed, including minute-exact rest boundaries.

**11 actual CLI commands** recreate the five-day/ten-seat plan (**[0,26]**), absence repair with locked commitments (**[1,28]**), a locked-absent infeasible case, and 12-node cutoff with a verified feasible incumbent. Re-solving the saved effective illness session reproduces both result JSON and schedule CSV byte-for-byte. Existing output directories are rejected without changing their result, a forged objective is rejected by `verify`, unknown locks and negative budgets produce no output folder.

## Findings, benchmark gaps and limits

No V1 correction is required. `dead_end` is correctly documented as a local exclusion witness under a particular partial assignment; proof of global infeasibility depends on exhausting the search. The verifier only establishes the supplied assignment's feasibility and arithmetic, as stated. Fairness counts shifts and ignores differing durations; all historical constraints are bounded by input horizon.

This reviewer did not measure performance on large competition data, and the author makes no such claim. A valuable substantive V3 is a stronger admissible fairness lower bound, with an independent equivalence oracle and measured node reductions on fixed instances. It must retain strict first-priority minimum disruption and honest `unknown` exits. Future source changes require affected-mechanism recheck.

## Evidence

- [Immutable source binding](ops-v1-evidence/source-binding.json)
- [Independent reproduction/oracle](ops-v1-evidence/review_probe.py)
- [All 160 oracle inputs and outcomes](ops-v1-evidence/oracle-matrix.json)
- [Oracle summary](ops-v1-evidence/oracle-summary.json)
- [Actual CLI commands](ops-v1-evidence/commands.json)
- [Current CLI results](ops-v1-evidence/cli-summary.json)
- [Declared tests](ops-v1-evidence/owner-tests.txt)

No publication, push or final V3 approval is implied by this V1 review.

## Accessible remote binding

Read-only Git object comparison independently confirms remote commit `3d52f04c32a92bd41324b67fe8599c7467603468` has the identical complete project tree `70e373891dcf927748e1e7879565064354ed9d51` as the reviewed local snapshot.
