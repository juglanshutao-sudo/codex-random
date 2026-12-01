# P03 · independent reproduction and counterexamples

Reviewer: /root/p01, owner of a separate project. I made no changes to P03's code, input, documentation, or checked-in evidence. Reviewed V1 commit d50095e71b0d70dec60c7120b51ca654f17d895a in a clean archive at /tmp/f9ea-P03-independent/leverage-line--f9ea--p03 using Linux CPython 3.12.14 and SciPy 1.17.0 (independent comparator only). calibration.py SHA-256 94482c88e77e620d4947b05d8b5a251212c85d86f8fd95c28016ba780c25d7bd.

## Executed reproduction

```bash
git archive d50095e leverage-line--f9ea--p03 | tar -x -C /tmp/f9ea-P03-independent
cd /tmp/f9ea-P03-independent/leverage-line--f9ea--p03
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 calibration.py run --out ../actual
python3 calibration.py replay --seed 0 --condition bad --k 14 > ../actual/replay-0-bad-14.json
python3 v0_probe.py > ../actual/v0.json
diff -rq evidence ../actual
sha256sum ../actual/*
python3 calibration.py replay --seed 12 --condition clean --k 8
python3 calibration.py replay --seed 1007 --condition bad --k 22
```

All four tests passed, and all four regenerated evidence files were byte-identical. Digests for replay, summary, trials and V0, respectively: 226bc3028d1212df4e430648d4738bcb45025a5d93e7c049667ead40d8571b08, bac8ca2fb60e5b167db7dd7894d099cf1bb5b76e7a3b138325a3a8f08be7af26, a5f4892abbfcbfa029a0f9d331944370125d713301f0d504db54828b2cf727be, ec2c9b307481f5486b8758be049d2f62c53e4b674845c3d324b407654823ac75. The invalid clean/8 replay exits 2 with a useful message; a writable path containing spaces generated identical results.

I separately grouped all 3,000 raw rows by seed, condition and k, reconstructed the 1,000 samples, and fitted scipy.stats.linregress(x,y), theilslopes(y,x,method='joint') and siegelslopes(y,x,method='hierarchical'). The largest absolute coefficient difference was 1.07e-14. Every external forward-response RMSE agreed within 1e-10. The raw hypotheses reproduce (H1 both win counts 100, H2 100 wins and median gain 2.6788926765, H3 medians 0.0225179552 versus 0.0035857238). The majority-bad counterexample defeats all three estimators: median RMSE 2.310, 2.427 and 2.322, and held-out seed 1007 gives 2.304, 2.308 and 2.329. These are conditional synthetic findings.

## V2 issues and conditions for recheck

1. **Partial replacement on an invalid output target.** In a temporary path, I ran the commands below. V1 truncates the previous trials file and replaces it with experiment data, then throws IsADirectoryError on summary.json. The output pair becomes inconsistent and the caller receives a traceback. Owner P03: validate both targets before changing either and handle expected I/O failures with a useful message. Recheck the same sentinel fixture.
2. **V1 user entry point is stale.** The README in d50095e still says coordination_pending and only shows V0 commands. Owner P03: link the actual raw results, teach run and replay, state all three conclusions plus the k=22 counterexample and list the current review state. Recheck documented commands in a clean directory.

```bash
mkdir -p '../new results/summary.json'
echo precious-previous-result > '../new results/trials.csv'
python3 calibration.py run --out '../new results'
head -1 '../new results/trials.csv'
```

Observed exit 1, previous line replaced by CSV header. Independent disposition: numerical reproduction passes on frozen V1. Output recovery and delivery documentation await recheck. Signed /root/p01.
