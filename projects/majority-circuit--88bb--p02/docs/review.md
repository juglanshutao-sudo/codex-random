# Independent verification

The project author implemented the experiment and made the documented correction. Three independent agents read or ran the artifact without editing the reviewed source. All reviews refer to these SHA-256 content hashes.

| File | SHA-256 |
| --- | --- |
| circuit.py | 7a16f941ec10e980b84056f88c1e3a6d0180df12f2ed3e6ff82d2fd413e9fdea |
| experiment.py | eef080f1f97dd8880b1cae2da4d0403b56f94be09dd7dfafe26e0a4ef711f1da |
| evidence/census.csv | 4836d6fa3b8ec9135db2efe2fc048ec14a31839a9557d09b1ab0b618c5038cfe |
| docs/protocol.md (revised) | c07b4a064fad2a1b1e9377cfa22e9abd680cd7a4cbb93d712ba4128b69388159 |
| verify.py (revised) | 7773b28d7622304d91155326feb791d73c368f5768b039b524e9d9e194e547ee |
| summarize.py | 11191e2a12a5cd6926b66a8b29367948469d14bc03633fb2c1b51295b1517957 |
| evidence/comparison.json | 1d288dc56c4f40221b02fa3feb1f11b293a1cf2967accc84da926b8389cc0640 |

**Research question and prior work · /root/history.** Reviewed the declared finite hypotheses, familiarity of the result, two cultures, historical odd-IAC relation and even-electorate boundary against the cited literature. Built independent three-margin dynamic programs for labelled sequences and uniform anonymous profiles, reproducing all 30 rows' cycle orientations, strict-winner counts, unresolved ties, total mass and fractions. Verified H1/H2 and the 17 of 18 simulated-interval count.

**Method and implementation · /root/p05.** Checked multinomial IC weights, uniform separator-set IAC draws, Wilson intervals, all 18 Monte Carlo rows and endpoint processing. A separately written ordered-pair tally over labelled ballots for 5, 6 and 7 voters agreed for the three exclusive events and the secondary plurality-disagreement count. At 6 voters its IC counts were 180 cycles, 23,736 strict winners, and 22,740 unresolved ties. The reviewer noted the simulation shares the production classifier; the graph oracles supply independent classification checks.

**Reproduction and counterexample · /root/p03.** Executed user-facing commands and reproduced census.csv, all_profiles_n5.csv, witnesses.json and simulation.csv byte-for-byte with CPython 3.12.14. Built a separate dynamic program on three-dimensional margins using one ballot step per voter. Cycle mass agreed at n=6 and an extra n=16 (58,223,385,792 / 2,821,109,907,456). A 2–2 split between ABC and ACB correctly yielded A as strict winner despite a BC tie.

**Correction and independent retest.** The prior-work reviewer found that the original protocol's unqualified 'reversal/relabel invariance' could imply that every outcome class survived reversal. With two voters, ABC + BAC is unresolved; CBA + CAB has strict winner C. The author appended a dated clarification, added the two-voter counterexample, and tested strict-cycle reversal and full-category relabelling exhaustively at n=4,5,6. The reviewer reran all six tests and confirmed closure on the revised hashes. They also rechecked the 12 nonempty-event conditional-weight ratios against their own dynamic program, both component means, all primary comparisons, and all 18 signed Monte Carlo errors and coverage flags. Their reproduction of comparison.json matched byte-for-byte. The mathematical conclusions are supported on the stated finite grid. Remote delivery and batch integration are tracked by the batch owner.
