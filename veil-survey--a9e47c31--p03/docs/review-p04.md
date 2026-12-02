# Independent reproduction and counterexamples

Reviewer /root/p04. V1 snapshot 542b45f. Tested using CPython 3.12.14. The reviewer changed no implementation.

Ran python3 -B -m unittest -v (four passes), generated the grid through the documented CLI and compared with evidence/risk.csv using cmp (identical). compare.py reported 140/22/6 clipped pair rankings and 0 projection increases across the design. Independently integrated the joint truth and response states for *every* n=4 row, with individual probabilities (1−p)(1−(1−c)b), (1−p)(1−c)b, p(1−(1−c)a), p(1−c)a. Enumerated 256 four-person sequences, computed observed count, clipped inverse and weighted squared error using Fraction. All 189 results matched CSV exactly. The reversal at p=1/2 (5/32 vs 37/256) disappears at p=1/20 (57101/320000 vs 5387059/25600000). The pairwise counts describe the prespecified finite grid.

One CLI issue assigned to P03. Entering python3 -B veil.py case --p 1/0 produces a traceback through Fraction and exits 1. Requested actionable argument-validation error with exit 2, including equivalent handling for --c and --ratio. Scientific results unaffected. Retest pending at V1.

V2 retest, CPython 3.12.14. Independently reran case with 1/0 for --ratio, --p and --c separately. Each returned exit 2, named the option and invalid value, and emitted no traceback. Five current tests passed. The CLI issue is closed.
