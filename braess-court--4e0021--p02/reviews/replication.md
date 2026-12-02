# Independent replication and counterexamples · P02

Reviewer /root/catchword, independent of authorship. 2026-12-01. Archived braess-court--4e0021--p02 from 84a4301acddc0947dd3a1739c2acee1bf60b68c9 into a fresh /tmp/cw-replica02. Linux x86_64, CPython 3.12.14. Supplemental optimizer used NumPy 2.3.5 and SciPy 1.17.0. Reviewed the frozen protocol, the two fixtures, enumeration and input pipeline. This role covers computation and counterexamples.

```sh
git archive 84a4301acddc0947dd3a1739c2acee1bf60b68c9:braess-court--4e0021--p02 | tar -x -C /tmp/cw-replica02
cd /tmp/cw-replica02
python -m unittest -v
python lab.py sweep --csv > new.csv
cmp evidence/sweep.csv new.csv
sha256sum new.csv
python verify_independent.py
python lab.py compare --cost -1
python lab.py compare bad-label.json
```

12 tests passed. The CSV reproduced byte for byte, SHA-256 ec97dcc77ef3cbd02d72c47f4f0a79e64b05231b3a81d13ca1b890a743b2a0b8. Independently reading the fractions gave 43 harmful, 19 beneficial and 250 neutral settings and extremes −13/16 and 1/2. Negative shortcut cost returned status 2.

For a second-method check I generated 24 asymmetric networks with a cycle and a direct path using Python random.Random(381). For each network use ordered edges SA, AT, SB, BT, AB, BA, ST, draw base and slope with rng.randrange(4) for each edge, then draw demand rng.randrange(1,10)/4. AB is the shortcut. My temporary verification script enumerated permutations of intermediate vertices A/B, formed their edge incidence matrix, and minimized b·x + k a·x² with SLSQP over nonnegative path flows summing to demand, with k=1/2 and 1. Before/after for both objectives gave 96 comparisons. Largest independent objective discrepancy was 7.91×10⁻¹⁴. The new cases gave 21 neutral and 3 beneficial outcomes. The frozen grid supplies the harmful counterexample to universal benefit. Neither sample establishes frequencies outside its design.

**Input defect.** In fixtures/parallel.json replace source and both from values with an unquoted JSON decimal 1.25. The CLI exits 0 and reports a feasible network. Since read_network uses parse_float=str, the decoder conflates this malformed node with the legitimate string "1.25". This can invent graph connectivity in mixed-type input. Preserve numeric type during parsing (e.g., Decimal), accept it only for cost and demand, and add a mixed-label test. Retest exact decimal costs and refusal of all numeric identifier fields.

**Disposition.** The registered results reproduced unchanged. Input-schema correction merits targeted retest. The numerical audit covers finite single-demand static graphs and does not test variable demand or empirical transport predictions.
