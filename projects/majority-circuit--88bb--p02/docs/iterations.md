# Research record

| Stage | Target and change | Actual evidence | Open issue at the time |
| --- | --- | --- | --- |
| V0 | Fix definitions and failure conditions before the sweep. Run the integer census on three voters. | 2 cyclic histograms of 56 versus 12 cyclic sequences of 216. A one-vote-per-ranking-type cycle can be replayed with ABC, BCA and CAB. | Test all registered sizes and a second implementation. |
| V1 | Add a reproducible 1–15 census, complete n=5 profile archive, deterministic simulation rows, CLI witness inspection, and labelled-order oracle. | 54,263 histograms, 30 exact rows, 252 raw five-voter profiles, 180,000 simulated elections. Author's tests include 9,330 labelled outcomes and the eight odd-n IAC formula values. | Assess interpretation, independent replication and robustness to voter parity. |
| V2 · independent correction | Restrict the reversal check to the strict-cycle indicator. The prior-work reviewer supplied an even electorate where full-category reversal fails. Added their explicit two-voter witness and expanded permutation and cycle-reversal checks to n=4,5,6. | Six tests pass, including the counterexample. The main census and its two primary hypotheses are unchanged. | Inspect weight sensitivity and make conclusions reproducible from raw tables. |
| V3 · deeper comparison | Inspect even electorates, retain distinct ties, and derive the conditional-weight identity explaining the sign reversal. Add a parity-separated scientific figure with a common vertical scale. | Six-voter IC/IAC cycle probability ratio 385/432, reversing the three-voter 14/9 ratio. Two voters can split all comparisons; four voters also have zero strict cycles in the full census. | Independent review and remote integration are tracked separately. |

Each count in the empirical extension follows from the raw masses in census.csv. The chosen voter range is a finite experimental scope. No inference about actual political outcomes is intended.
