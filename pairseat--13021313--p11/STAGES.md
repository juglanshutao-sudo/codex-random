# Development record

## V0 · Sparse comparison probe

The uncertainty was whether a finite regularized fit could coexist with honest treatment of an unobserved item. The probe supplied three A-over-B votes, one B-over-A vote and an isolated C. An independent bisection on the exact scalar derivative gave a fitted contrast of 0.683623839. The three-item solver agreed within 10⁻⁸ and C retained its unit prior SD. Reproduce with `python3 -B evidence/probe.py`. The original [output](evidence/v0.txt) records the residual. The probe did not yet offer persistent sessions or user entry.

## V1 · Working local session

A fixed question and catalogue feed interactive and explicit-ID judgments, a transactional SQLite journal, append-only undo, within-component ranking, split and cycle reports, and JSON audit export. Dense standard-library linear algebra and a 100-candidate limit keep installation and operating cost at zero. Sparse-data uncertainty and preference cycles are the main inferential limits. The demonstration uses four actual catalogue entries and original author-entered choices.

Reproduce with `python3 -B samples/replay.py` and `python3 -B -m unittest discover -s tests -v`. [Replay output](evidence/v1-workflow.txt) and [eight test results](evidence/v1-tests.txt) record the actual runs. The probe independently checks the fit; the suite also checks covariance, complete separation, a known ordering, opposing votes, a four-item cycle, disconnected groups, Unicode/paths, correction, invalid input, concurrent writes and reopening. The demo's first three judgments connect all four works and the full session exports five active votes from seven events.

This freeze is available for independent review. Remaining gaps include side assignment by catalogue order and uncertainty about the adequacy of a small number of judgments. Further work will use actual review observations and reproducible comparison evidence.

## V2 · Invalid undo IDs and damaged sessions

The [independent V1 review](reviews/ordinary.md) verified normal fitting and reopening against an independent scalar oracle and reported two uncaught exceptions. We reproduced the failing CLI behaviors before changing storage. Explicit undo IDs now pass positive signed-64-bit bounds checking before SQLite binding. The session reader checks for exactly one metadata row in each read or write transaction. An empty session produces a diagnostic on ranking, export, voting and undo. These checks preserve the damaged database bytes and the healthy session's existing journal.

Run `python3 -B -m unittest discover -s tests -v`. [The V2 execution](evidence/v2-tests.txt) passed ten tests, including the signed-64-bit endpoints, a 32-digit value, byte preservation and an ordinary successful correction after rejection. The sample replay and scalar probe also passed. The independent V1 source commit was `5ce5ec389151014d504326521082df9f09e987da`.
