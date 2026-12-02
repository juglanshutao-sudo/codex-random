# P11 independent ordinary review — 2026-12-01

Reviewed the archived project at commit `5ce5ec389151014d504326521082df9f09e987da`. I used a new four-item CSV and a fresh SQLite session. Every training, correction and export step started a new CLI process. The author’s demo and tests were not used as the numeric oracle.

## Results

- Cold export showed four singleton groups with score zero, SD one and rank one. I used `choose` for the first A>B vote, then `vote` to reach A:B = 4:1 and C:D = 1:0. Rank showed two groups and restarted ranks. Suggest selected the unobserved A/C bridge and showed gap SD 1.228.
- Bisection of the two-item MAP equation `s - wins + (wins + losses) sigmoid(2s) = 0` produced positive scores 0.448446671811 and 0.337415807171. Agreement with exported scores was within 1.2e-16. Marginal SDs 0.814568541796 and 0.919516612973 agreed within 1e-8 with the analytic inverse of each 2×2 Hessian.
- Self-vote, unknown candidate, invalid choice, cancel and unknown ordinary vote ID preserved the complete audit. Adding A>C connected the groups. Revoking vote 7 with a note restored the complete prior analysis and prior active IDs after reopening. Both journal entries survived. Export to a fresh file matched stdout JSON exactly and repeat export preserved the old file.

## Findings to close

1. `undo 99999999999999999999999999999999` accepts Python's integer, then exposes an uncaught SQLite INTEGER conversion OverflowError traceback. The audit stays intact. Reject IDs outside the positive signed 64-bit range with the existing user-facing diagnostic convention, then check that ordinary correction still works.
2. A database with `PRAGMA user_version=1` and an empty `session(question TEXT, created_utc TEXT)` table reaches `dict(None)` on `rank`, exposing a TypeError traceback. Reject a missing session row with a useful diagnostic and keep the original bytes. This is a damaged-session recovery edge case.

Verdict: mathematical fit, normal guided workflow and persistence passed. Two malformed-input paths require regression fixes and independent retest.
