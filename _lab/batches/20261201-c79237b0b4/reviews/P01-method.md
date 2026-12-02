# P01 independent method and implementation review

Reviewed by /root/p04 on 2026-12-01, independently of authorship. Frozen source commit 875730c, extracted by git archive to a separate directory, CPython 3.12.14/Linux. SHA-256 bindings follow.

| Item | SHA-256 |
|---|---|
| PROTOCOL.md | c7cb9a69f5891b121f3ac4dc64d0daafac0012381be4f86f77e81b836a7b525f |
| raking.py | 97c74f989e115c183a1e0589373a1568dd5abb303b460bc900f852c95048f9a8 |
| study.py | e1ba5017e4bc271867874224685759cd54e45e3e509d929a07ac7240dc490816 |
| evidence/study/pairs.jsonl.gz | 8b93afc70e2156925150373f6141243ff8e443f89a36a67295139adbc1d9c783 |

## Registered method

The generator reuses all random draws over the four cells within each seed. The solver receives weights and margins only. Both algorithms use equal starting information and identical first-sweep operations. Stopping uses marginal discrepancy, while TV uses hidden truth after fitting. I read the generator, solver, stopping and claim aggregation, and the feasibility characterization for subset demands in Pukelsheim’s treatment. The reported 256-instance conclusions have the advertised scope. [Pukelsheim](https://www.math.uni-augsburg.de/htdocs/emeriti/pukelsheim/2014b.pdf)

I independently loaded all 256 compressed rows, calculated row/column sums and normalized joint TV with NumPy, and compared against stored ipf_error and ipf_tv. Largest absolute disagreement was 8.33e-17. The author's eight tests passed. For 300 additional 3×3 random binary supports and integer margins I used SciPy HiGHS linprog as an independent feasibility oracle. The equality constraints were all three row and three column totals. Every forbidden cell had bounds (0,0). With random.Random(2194), draw nine binary entries, three row sums uniformly from 0..5 (replace first by 1 if all zero), then two random cut points in 0..sum(rows) to partition the column totals. All 300 feasibility decisions matched, including zero margins and closed supports.

## V2 requested changes

* **P01-M1 · false infeasibility through intermediate underflow.** From the project directory run `python3 -B -c 'from raking import compare; print(compare([[1e-200,1e200]],[1e200],[1e-200,1e200]))'`. Both margins already match in the implementation's summation arithmetic. V1 raises ValueError saying scaling underflows a positive cell. The quotient x/mass underflows before multiplication restores the representable result. A globally rescaled case with targets [2e200], [2e-200,2e200] has the same problem. Owner /root/p01 should use a scale-safe ratio/product evaluation or fallback on under/overflow. Recheck both cases and genuine nonrepresentability.
* **P01-M2 · exact Hall obstruction hidden by tolerance.** Run `python3 -B -c 'from raking import compare; print(compare([[1,0],[0,1]],[10**16+2,10**16-2],[10**16,10**16]))'`. These integers and the two-unit row-0 deficit are exactly representable. V1 reports evaluated/converged in one sweep with relative error 1e-16. The 16-ULP feasibility threshold suppresses a certifiably impossible component independently of fit tolerance. Owner /root/p01 should preserve exact caller-supplied integer margins for support decisions or otherwise provide an exactness-aware certificate, with clear handling of rounded real margins. Recheck this case, structural cut, and the original experiment.

Decision at V1: the registered analysis passed. The general fitting and infeasibility interfaces need the two corrections above and independent recheck.

## Independent V2/V3 disposition

2026-12-01 UTC, same reviewer. Reviewed V3 raking.py SHA-256 1fcfad3b520bcc9357cd1ed4ddabdeb36be1fc1e97b31d92ff48064287cb0367, bounds.py 20276361264b40b006e33bb6814b369d43591c8ef3b9304c6e1233e3a102e005, bench.py f0a3a8a273a4c150a2b22295d6f85a76a06846a9f1e7fa7a9719b8c786510f36. All entries in evidence/v3.sha256 matched. The two M1 one-row examples now return exactly the requested columns in one sweep at relative error zero, and a truly unrepresentable positive output raises a targeted ValueError. M2 now returns an exact integer cut with chosen rows [0], reachable columns [0], demand 10000000000000002, capacity 10000000000000000 and deficit 2. Both issues are closed.

For V3 I generated 60 fresh feasible 3×4 support masks using random.Random(820434), drawing twelve binary support indicators followed by twelve weights from 0..4, multiplying elementwise to choose a witness table. Its margins were supplied to cell_bounds. For each of the 12 cells I independently minimized and maximized that coordinate with a SciPy HiGHS linear program whose only constraints were the margins, nonnegativity and structural zeros. All 1,440 extrema agreed within 1e-9. `python3 -B -m unittest -q` passed 13 tests; `python3 -B evidence/verify_v1.py` verified all 256 pairs and byte-level replay of the CSV, compressed records and summary. Revised methods and identification bounds pass this independent review.
