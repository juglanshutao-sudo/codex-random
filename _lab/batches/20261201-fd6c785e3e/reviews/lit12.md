# Independent review of research questions, references, estimands and claims

Reviewer: /root/rv_lit (literature/problem reviewer), unaffiliated with implementation, 2026-12-02 UTC. Subject commit ee04a34a5d023331b5e5100fb7f14188477d2da3 for both projects. I extracted only the two project trees with git archive into /tmp/review-lit12, reviewed the frozen text and source, regenerated results, and wrote a [separate numerical audit](scripts/lit/audit_p01_p02.py). I used no project functions in the audit. No original project files were altered. The Git design freeze for both was 03b2a8de002464a56916510e67b6fbc43e47fac5; git diff 03b2a8d ee04a34 -- <project>/DESIGN.md is empty for each. At the design freeze each project contained its design alone. 9b0cf89271766b53225eab39a3312f9d06662ddc contains the later probes. Git establishes the sequence within the repository.

## P01

**Decision: finite-grid primary finding supported.** The question has a prespecified target, a strict three-class rule, an equal-weight finite census and a 25% retention criterion. Certifying zero requires both endpoints zero. Assigning zero in the positive-weight missing cell is a call even when it yields a tie. The identified set assumes unconstrained latent rates in [0,1], population rates known on observed cells, target shares fixed. The normalized target differs from the empirical group composition used for Kitagawa's identity. These distinctions appear in both study and report.

I verified that the published projection of composition and rate effects expands to the crude difference. The source records for Kitagawa and Simpson identify their original articles. Simpson addresses the danger of mechanically interpreting marginal tables, and neither paper asserts validity of a sign decision under arbitrary missing rates. NCHS actually writes its direct-adjustment target as a sum of group rates times normalized reference counts and illustrates how changing standards changes comparisons. The report uses the decomposition and standardization as background and supplies its own bound and empirical census. I verified the publisher metadata for Kitagawa; publisher full-text access was restricted. [Kitagawa (1955)](https://doi.org/10.1080/01621459.1955.10501299) · [Simpson's original paper](https://math.bme.hu/~marib/bsmeur/simpson.pdf) · [NCHS direct-method formula](https://www.cdc.gov/nchs/hus/sources-definitions/age-adjustment.htm)

I ran the following from the extracted P01 directory and recovered byte-identical CSV and summary. Seven tests passed.

```sh
python3 -B reversal.py study /tmp/review-lit12/p01-out
cmp data/trials.csv /tmp/review-lit12/p01-out/trials.csv
cmp data/summary.json /tmp/review-lit12/p01-out/summary.json
python3 -B -m unittest -v
python3 /tmp/fd6-reviews/scripts/lit/audit_p01_p02.py /tmp/review-lit12
```

Independently traversing the raw CSV yielded exactly 7,500 distinct (4 numeric rates, target, masked cell) keys in the declared domain. For every row I recomputed the full contrast by rational arithmetic, substituted both extremal values into the original expression, and compared both endpoints, the reported classified sign, zero-imputation sign, and separately renormalized available-case sign. No disagreements. The scoring yielded 2,920 correct, 0 wrong, 4,580 abstentions for bounds; 5,000 correct and 2,500 wrong for zero-fill; 5,516 correct and 1,984 wrong for available-case. Three-class retention is 146/375, directional retention is 73/172. Both denominators and the primary conclusion are correct. The 7,500 tuples are not 7,500 independent patients or random study estimates; the report explicitly states the finite-census scope.

## P02

**Decision: primary and secondary calculations supported for the stated model.** The charter fixes iid Bernoulli p=.5, α=.05, integer looks 10–100, two thresholds (CP ever-exclusion ≥.10 and mixture ever-exclusion ≤.05), terminal coverage and width plus five p values and three schedules. Its equality convention, nonnegative mixture argument, and use of nonnested intervals are consistent. The common stopping-time calculation is for CP's first exclusion or the horizon; that is a different random variable from the mixture's own first-exclusion time.

Clopper and Pearson derive fixed-sample binomial confidence limits. Howard et al. define uniform-over-time confidence sequences and discuss mixture construction, and Waudby-Smith and Ramdas develop nonnegative betting martingales for bounded means. Together they support the fixed-time and time-uniform baseline choices. The project claims its own finite-horizon risk and expected widths at the specified parameters. The publications do not supply those measurements or establish performance for dependent streams. [Clopper & Pearson original paper](https://www.barestatistics.nl/uploads/1/1/7/9/11797954/clopper__pearson_1934.pdf) · [Howard et al.](https://arxiv.org/abs/1810.08240) · [Waudby-Smith & Ramdas](https://arxiv.org/abs/2010.09686)

I ran the following from the extracted P02 directory. The output was 15 conditions, 510 look-level rows and 91 path looks. The six substantive regenerated evidence files (including oracle and probe) were byte-identical; seven tests passed.

```sh
python3 -B experiment.py --out /tmp/review-lit12/p02-out
python3 -B oracle.py > /tmp/review-lit12/p02-out/oracle.csv
python3 -B probe.py > /tmp/review-lit12/p02-out/probe.txt
diff -qr -x tests.txt evidence /tmp/review-lit12/p02-out
python3 -B -m unittest -v
python3 /tmp/fd6-reviews/scripts/lit/audit_p01_p02.py /tmp/review-lit12
```

Using separate SciPy binomial CDF/SF calls, beta log functions, inverse-beta quantiles for CP widths and a Brent root finder for mixture widths, I propagated a pair of survivor distributions independently through all 15 conditions. Across both ever-risks, both terminal risks, both terminal mean widths and the common-stop risk, maximum absolute error across conditions was 3.331e-15. At the primary condition the independent results were CP ever .20826824449592973, mixture ever .019701829563270157, CP terminal .03520020021770476, mixture terminal .0008737198369123699, common-stop mixture .001953125, and expected widths .20239474416953954 / .3218963583624717. The committed integer first-crossing risks were 8250355160742035606406084329/39614081257132168796771975168 and 6243759017868497011345283515/316912650057057350374175801344. The .01 and .99 rows correctly demonstrate that the CP doubling threshold need not hold at extreme probabilities. I found no primary or secondary numerical claim requiring correction.
